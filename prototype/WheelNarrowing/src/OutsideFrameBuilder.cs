using System.Collections.Generic;
using UnityEngine;

namespace WheelNarrowing
{
    /// Generates the outside frame (one bar per side with a journal box at each driving axle) and the
    /// cranks (on each axle end, turning with the wheel: hub boss + crank web in the counterweight's outer
    /// plane: an arm from the counterweight through the hub to the crank pin, Hartford style).
    internal static class OutsideFrameBuilder
    {
        private const string PartName = "NarrowGauge_Generated";
        private const float CrankThickness = 0.04f;
        private const float HubRadius = 0.16f;
        private const float ArmHalfWidth = 0.09f;
        private const float JournalRadius = 0.085f;

        public static void Build(Transform body, List<(MeshFilter mf, NarrowResult res)> wheels)
        {
            if (wheels.Count == 0) return;

            // Cranks: children of each wheelset's LOD0 transform, so they rotate with the wheel.
            foreach (var (mf, res) in wheels)
            {
                var pb = new PartBuilder(res.PaintUV, res.SteelUV);
                foreach (float side in new[] { -1f, 1f })
                {
                    float outer = res.CounterweightOuter;
                    // Axle end, out through the frame to the crank's outer face (steel).
                    AddCylinder(pb, side, res.NewOuterFace - 0.01f, outer + 0.008f, 0f, 0f, JournalRadius, 1);
                    // Hub boss pressed on the axle, from the frame out to the crank's outer plane.
                    AddCylinder(pb, side, res.OutboardLimit, outer, 0f, 0f, HubRadius, 0);
                    // Crank arm in the outer plane: from the counterweight crescent, through the hub, out to the pin.
                    float x0 = outer - CrankThickness, x1 = outer - 0.002f;
                    float pinDist = res.PinCentre.magnitude;
                    float angle = Mathf.Atan2(res.PinCentre.y, res.PinCentre.x) * Mathf.Rad2Deg; // (y,z) -> rotation about X from +Y
                    float bx0 = side > 0 ? x0 : -x1, bx1 = side > 0 ? x1 : -x0;
                    pb.AddBoxRotatedX(new Vector3(bx0, -(res.CounterweightInnerR + 0.03f), -ArmHalfWidth),
                                      new Vector3(bx1, pinDist, ArmHalfWidth), angle, 0);
                    // Boss around the crank pin.
                    AddCylinder(pb, side, x0, x1, res.PinCentre.x, res.PinCentre.y, res.PinBossRadius, 0);
                }
                // Place the crank in axle space (body-aligned, origin on the axle) but parented to the
                // rotating wheelset so it turns with the wheel.
                GameObject crank = Attach(mf.transform, pb.ToMesh("NarrowGauge_Crank"), mf, res);
                crank.transform.position = mf.transform.TransformPoint(res.AxleLocal);
                crank.transform.rotation = body.rotation;
                Vector3 ps = mf.transform.lossyScale, bs = body.lossyScale;
                crank.transform.localScale = new Vector3(bs.x / ps.x, bs.y / ps.y, bs.z / ps.z);
            }

            // Frame: in body space, spanning all driving axles.
            NarrowResult r0 = wheels[0].res;
            float frameIn = r0.NewOuterFace + 0.012f, frameOut = r0.OutboardLimit - 0.006f;
            float zMin = float.MaxValue, zMax = float.MinValue, ySum = 0f;
            var axles = new List<Vector3>();
            foreach (var (mf, res) in wheels)
            {
                Vector3 p = body.InverseTransformPoint(mf.transform.TransformPoint(res.AxleLocal));
                axles.Add(p);
                zMin = Mathf.Min(zMin, p.z); zMax = Mathf.Max(zMax, p.z); ySum += p.y;
            }
            float y = ySum / wheels.Count;
            float reach = 0.85f * r0.RMax;

            var frame = new PartBuilder(r0.PaintUV, r0.SteelUV);
            foreach (float side in new[] { -1f, 1f })
            {
                // Main bar.
                AddBox(frame, side, frameIn, frameOut, y - 0.10f, y + 0.24f, zMin - reach, zMax + reach);
                // Journal boxes / pedestals at each axle, slightly proud of the bar.
                foreach (Vector3 a in axles)
                    AddBox(frame, side, frameIn - 0.006f, frameOut + 0.004f, a.y - 0.24f, a.y + 0.30f, a.z - 0.16f, a.z + 0.16f);
            }
            Attach(body, frame.ToMesh("NarrowGauge_OutsideFrame"), wheels[0].mf, r0);

            Loader.Log($"Built outside frame: {axles.Count} axles, z [{zMin:F2},{zMax:F2}], axle y {y:F2}, frame |x| [{frameIn:F3},{frameOut:F3}]");
        }

        private static void AddCylinder(PartBuilder pb, float side, float absX0, float absX1, float y, float z, float radius, int sub)
        {
            if (side > 0) pb.AddCylinderX(absX0, absX1, y, z, radius, sub);
            else pb.AddCylinderX(-absX1, -absX0, y, z, radius, sub);
        }

        private static void AddBox(PartBuilder pb, float side, float absX0, float absX1, float y0, float y1, float z0, float z1)
        {
            float x0 = side > 0 ? absX0 : -absX1, x1 = side > 0 ? absX1 : -absX0;
            pb.AddBox(new Vector3(x0, y0, z0), new Vector3(x1, y1, z1), 0);
        }

        /// Adds a renderer for the generated mesh under `parent`, borrowing materials, layer and
        /// rendering settings from the wheelset renderer.
        private static GameObject Attach(Transform parent, Mesh mesh, MeshFilter source, NarrowResult res)
        {
            var go = new GameObject(PartName);
            go.layer = source.gameObject.layer;
            go.transform.SetParent(parent, worldPositionStays: false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            var srcRenderer = source.GetComponent<MeshRenderer>();
            if (srcRenderer != null)
            {
                Material[] mats = srcRenderer.sharedMaterials;
                Material Pick(int i) => mats.Length == 0 ? null : mats[Mathf.Clamp(i, 0, mats.Length - 1)];
                mr.sharedMaterials = new[] { Pick(res.PaintSub), Pick(res.SteelSub) };
                mr.shadowCastingMode = srcRenderer.shadowCastingMode;
                mr.receiveShadows = srcRenderer.receiveShadows;
                mr.renderingLayerMask = srcRenderer.renderingLayerMask;
                mr.lightProbeUsage = srcRenderer.lightProbeUsage;
                mr.reflectionProbeUsage = srcRenderer.reflectionProbeUsage;
            }
            return go;
        }
    }
}
