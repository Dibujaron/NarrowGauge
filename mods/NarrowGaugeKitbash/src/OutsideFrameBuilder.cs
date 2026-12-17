using System.Collections.Generic;
using UnityEngine;

namespace NarrowGaugeKitbash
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

        /// paint: the stock frame's paint (FrameSqueezer), used for the frame and the cranks' painted parts.
        /// Without it they take the wheel's own paint sample, which on some models (G-16) is a bare-steel texel.
        public static void Build(Transform body, List<(MeshFilter mf, NarrowResult res)> wheels, FrameSqueezer.FramePaint paint = null)
        {
            if (wheels.Count == 0) return;

            // Wheels with no pin found on a side borrow it from another driver (all cranks on a side share phasing).
            for (int side = 0; side < 2; side++)
            {
                CrankSide donor = null;
                foreach (var (_, r) in wheels) if (r.Sides[side].HasPin) { donor = r.Sides[side]; break; }
                if (donor == null) continue;
                foreach (var (_, r) in wheels)
                {
                    CrankSide cs = r.Sides[side];
                    if (cs.HasPin) continue;
                    cs.HasPin = true; cs.PinCentre = donor.PinCentre; cs.PinBossRadius = donor.PinBossRadius;
                    cs.PinLocal = r.MeshFromAxle.MultiplyPoint3x4(new Vector3(side == 0 ? -1f : 1f, cs.PinCentre.x, cs.PinCentre.y));
                }
            }

            SharePaint(wheels);

            // Cranks: children of each wheelset's LOD0 transform, so they rotate with the wheel.
            foreach (var (mf, res) in wheels)
            {
                var pb = new PartBuilder(paint?.UV ?? res.PaintUV, res.SteelUV);
                for (int side = 0; side < 2; side++)
                {
                    CrankSide cs = res.Sides[side];
                    float sign = side == 0 ? -1f : 1f;
                    if (!cs.HasPin) continue;
                    float outer = Mathf.Max(cs.CrankOuter, res.OutboardLimit + CrankThickness + 0.02f);
                    float x0 = outer - CrankThickness, x1 = outer - 0.002f;
                    float pinDist = cs.PinCentre.magnitude;
                    float pinAngle = Mathf.Atan2(cs.PinCentre.y, cs.PinCentre.x) * Mathf.Rad2Deg;
                    // Axle end, out through the frame to the crank's outer face (steel).
                    AddCylinder(pb, sign, res.NewOuterFace - 0.01f, outer + 0.008f, 0f, 0f, JournalRadius, 1);
                    // Hub boss pressed on the axle, from the frame out to the crank's outer plane.
                    AddCylinder(pb, sign, res.OutboardLimit, outer, 0f, 0f, HubRadius, 0);
                    // Crank arm in the outer plane, from the hub out to the pin.
                    float bx0 = sign > 0 ? x0 : -x1, bx1 = sign > 0 ? x1 : -x0;
                    pb.AddBoxRotatedX(new Vector3(bx0, 0f, -ArmHalfWidth), new Vector3(bx1, pinDist, ArmHalfWidth), pinAngle, 0);
                    // Boss around the crank pin.
                    AddCylinder(pb, sign, x0, x1, cs.PinCentre.x, cs.PinCentre.y, cs.PinBossRadius, 0);

                    // Counterweight opposite the pin. Existing ones get a web from the hub out to them, so they are
                    // visibly carried by the crank; missing ones are generated (crescent + web).
                    float cwAngle = cs.HasCounterweight ? cs.CwAngle : pinAngle + 180f;
                    float half = cs.HasCounterweight ? cs.CwHalfAngle : 55f;
                    float cwIn = cs.HasCounterweight ? cs.CwInnerR : 0.42f * res.RMax;
                    float wx0 = sign > 0 ? x0 : -x1, wx1 = sign > 0 ? x1 : -x0;
                    pb.AddSectorX(wx0, wx1, 0f, cwIn + 0.04f, cwAngle, half * 0.85f, 0);
                    if (!cs.HasCounterweight)
                    {
                        float cx0 = outer - 0.075f, cx1 = outer;
                        pb.AddSectorX(sign > 0 ? cx0 : -cx1, sign > 0 ? cx1 : -cx0, cwIn, 0.82f * res.RMax, cwAngle, half, 0);
                    }
                }
                // Place the crank in axle space (body-aligned, origin on the axle) but parented to the
                // rotating wheelset so it turns with the wheel.
                GameObject crank = Attach(mf.transform, pb.ToMesh("NarrowGauge_Crank"), mf, res, paint);
                // Fixed in the wheel mesh's frame as measured, so it stays in phase whatever pose the wheel is in now.
                crank.transform.localPosition = res.AxleLocal;
                crank.transform.localRotation = res.MeshFromAxle.rotation;
                crank.transform.localScale = res.MeshFromAxle.lossyScale;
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

            var frame = new PartBuilder(paint?.UV ?? r0.PaintUV, r0.SteelUV);
            foreach (float side in new[] { -1f, 1f })
            {
                // Main bar.
                AddBox(frame, side, frameIn, frameOut, y - 0.10f, y + 0.24f, zMin - reach, zMax + reach);
                // Journal boxes / pedestals at each axle, slightly proud of the bar.
                foreach (Vector3 a in axles)
                    AddBox(frame, side, frameIn - 0.006f, frameOut + 0.004f, a.y - 0.24f, a.y + 0.30f, a.z - 0.16f, a.z + 0.16f);
            }
            Attach(body, frame.ToMesh("NarrowGauge_OutsideFrame"), wheels[0].mf, r0, paint);

            Loader.Log($"Built outside frame: {axles.Count} axles, z [{zMin:F2},{zMax:F2}], axle y {y:F2}, frame |x| [{frameIn:F3},{frameOut:F3}]");
        }

        /// Each wheel samples its paint colour from its own mesh (counterweight, else crank pin). A main driver
        /// modelled differently can land on another part of the texture (P-18: its pin maps to a near-black
        /// texel), so its cranks come out a different shade. When most drivers agree on a paint sample (same
        /// material, same UV), the rest take it too.
        private static void SharePaint(List<(MeshFilter mf, NarrowResult res)> wheels)
        {
            if (wheels.Count < 3) return;
            Material PaintMat((MeshFilter mf, NarrowResult res) w)
            {
                var r = w.mf.GetComponent<MeshRenderer>();
                if (r == null) return null;
                Material[] m = r.sharedMaterials;
                return m.Length == 0 ? null : m[Mathf.Clamp(w.res.PaintSub, 0, m.Length - 1)];
            }
            // Near-identical wheel meshes (P-18 front and rear) sample slightly different spots: match within a
            // small UV distance, and materials by name (instances can differ).
            bool Same((MeshFilter mf, NarrowResult res) a, (MeshFilter mf, NarrowResult res) b) =>
                PaintMat(a)?.name == PaintMat(b)?.name && (a.res.PaintUV - b.res.PaintUV).sqrMagnitude < 0.02f * 0.02f;

            foreach (var w in wheels)
                Loader.Log($"  paint sample {w.mf.sharedMesh.name}: uv {w.res.PaintUV.x:F4},{w.res.PaintUV.y:F4} sub {w.res.PaintSub} material {PaintMat(w)?.name ?? "none"}");

            foreach (var donor in wheels)
            {
                int agree = 0;
                foreach (var w in wheels) if (Same(donor, w)) agree++;
                if (agree * 2 <= wheels.Count) continue;
                Material mat = PaintMat(donor);
                foreach (var w in wheels)
                {
                    if (Same(donor, w)) continue;
                    var r = w.mf.GetComponent<MeshRenderer>();
                    int sub = r == null ? -1 : System.Array.FindIndex(r.sharedMaterials, m => m != null && m.name == mat?.name);
                    if (sub < 0) continue;
                    Loader.Log($"  {w.mf.sharedMesh.name}: paint sample taken from {donor.mf.sharedMesh.name} ({agree} of {wheels.Count} drivers agree)");
                    w.res.PaintUV = donor.res.PaintUV;
                    w.res.PaintSub = sub;
                }
                return;
            }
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
        private static GameObject Attach(Transform parent, Mesh mesh, MeshFilter source, NarrowResult res, FrameSqueezer.FramePaint paint)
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
                mr.sharedMaterials = new[] { paint?.Material ?? Pick(res.PaintSub), Pick(res.SteelSub) };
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
