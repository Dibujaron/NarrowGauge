using System.Collections.Generic;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// Generates the cranks on each axle end, turning with the wheel: hub boss + crank web in the counterweight's
    /// outer plane, an arm from the counterweight through the hub to the crank pin, Hartford style. The outside
    /// frame itself is the stock one, bent out by FrameBender (a generated frame was used until 0.5.0).
    internal static class OutsideFrameBuilder
    {
        private const string PartName = "NarrowGauge_Generated";
        private const float CrankThickness = 0.04f;
        private const float HubRadius = 0.16f;
        private const float ArmHalfWidth = 0.09f;
        private const float JournalRadius = 0.085f;

        /// paint: the stock frame's paint (FrameBender), used for the cranks' painted parts.
        /// Without it they take the wheel's own paint sample, which on some models (G-16) is a bare-steel texel.
        public static void Build(Transform body, List<(MeshFilter mf, NarrowResult res)> wheels, FrameBender.FramePaint paint = null)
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

            // Cranks: children of each wheelset's LOD0 transform, so they rotate with the wheel. Everything stays
            // inside |x| <= outer - 0.002: the side rods sweep the whole crank face just outboard of it. Detail is
            // made by stepping faces in from there (arm proud of the web, rim proud of the counterweight's face).
            foreach (var (mf, res) in wheels)
            {
                var pb = new PartBuilder(paint?.UV ?? res.PaintUV, res.SteelUV, FrameTextures.Enabled, res.RMax);
                for (int side = 0; side < 2; side++)
                {
                    CrankSide cs = res.Sides[side];
                    float sign = side == 0 ? -1f : 1f;
                    if (!cs.HasPin) continue;
                    float outer = Mathf.Max(cs.CrankOuter, res.OutboardLimit + CrankThickness + 0.02f);
                    float x0 = outer - CrankThickness, x1 = outer - 0.002f;
                    float pinDist = cs.PinCentre.magnitude;
                    float pinAngle = Mathf.Atan2(cs.PinCentre.y, cs.PinCentre.x) * Mathf.Rad2Deg;
                    // Axle end, out through the frame to the crank's outer face (oily; the steel texel read as a hole).
                    AddCylinder(pb, sign, res.NewOuterFace - 0.01f, outer + 0.008f, 0f, 0f, JournalRadius, 0);
                    // Hub boss pressed on the axle, from the frame out nearly to the crank's outer plane, and the
                    // keeper nut on its face.
                    AddCylinder(pb, sign, res.OutboardLimit, x1 - 0.012f, 0f, 0f, HubRadius, 0);
                    AddCylinder(pb, sign, x1 - 0.014f, x1, 0f, 0f, 0.10f, 0, 6, pinAngle);
                    // Crank arm in the outer plane, from the hub out to the pin, edges chamfered, a step behind the nut and pin boss.
                    var (bx0, bx1) = Span(sign, x0, x1 - 0.010f);
                    pb.AddBoxRotatedX(new Vector3(bx0, -0.02f, -ArmHalfWidth), new Vector3(bx1, pinDist, ArmHalfWidth), pinAngle, 0, 0.012f);
                    // Boss around the crank pin.
                    AddCylinder(pb, sign, x0, x1, cs.PinCentre.x, cs.PinCentre.y, cs.PinBossRadius, 0);

                    // Counterweight opposite the pin. Existing ones get a web from the hub out to them (recessed
                    // behind the arm, two bolts), so they are visibly carried by the crank; missing ones are generated:
                    // a cast crescent with a raised rim, a recessed face and three bolts.
                    float cwAngle = cs.HasCounterweight ? cs.CwAngle : pinAngle + 180f;
                    float half = cs.HasCounterweight ? cs.CwHalfAngle : 55f;
                    float cwIn = cs.HasCounterweight ? cs.CwInnerR : 0.42f * res.RMax;
                    var (wx0, wx1) = Span(sign, x0, x1 - 0.018f);
                    pb.AddSectorX(wx0, wx1, 0f, cwIn + 0.04f, cwAngle, half * 0.85f, 0);
                    if (cs.HasCounterweight)
                    {
                        foreach (float f in new[] { -0.4f, 0.4f })
                            BoltPolar(pb, sign, x1 - 0.020f, x1 - 0.009f, 0.72f * cwIn, cwAngle + f * half, 0.02f);
                    }
                    else
                    {
                        float rOut = 0.82f * res.RMax, rimW = 0.035f;
                        float cx0 = outer - 0.075f;
                        var (rx0, rx1) = Span(sign, cx0, x1);
                        pb.AddSectorX(rx0, rx1, rOut - rimW, rOut, cwAngle, half, 0);
                        var (fx0, fx1) = Span(sign, cx0, x1 - 0.014f);
                        pb.AddSectorX(fx0, fx1, cwIn, rOut - rimW, cwAngle, half, 0);
                        float rb = 0.5f * (cwIn + rOut - rimW);
                        foreach (float f in new[] { -0.5f, 0f, 0.5f })
                            BoltPolar(pb, sign, x1 - 0.016f, x1 - 0.004f, rb, cwAngle + f * half, 0.022f);
                    }
                }
                // Place the crank in axle space (body-aligned, origin on the axle) but parented to the
                // rotating wheelset so it turns with the wheel.
                Place(Attach(mf.transform, pb.ToMesh("NarrowGauge_Crank"), mf, res, paint));

                // The stock counterweight castings have no rust in Years of Service's maps (on the stock engine they sit
                // behind the frame's line). A skin in the frame's aged texture covers them; FrameGrime shows it with the wear.
                if (FrameGrime.Wanted && res.Sides[0].CwTriangles.Count + res.Sides[1].CwTriangles.Count > 0)
                {
                    var skin = new PartBuilder(res.PaintUV, res.SteelUV, true, res.RMax);
                    foreach (CrankSide cs in res.Sides) skin.AddSkin(cs.CwTriangles, 0);
                    GameObject go = Attach(mf.transform, skin.ToMesh("NarrowGauge_CounterweightGrime", 0.0015f), mf, res, paint);
                    go.name = FrameGrime.SkinName;
                    go.GetComponent<MeshRenderer>().enabled = false;
                    Place(go);
                }

                // Fixed in the wheel mesh's frame as measured, so it stays in phase whatever pose the wheel is in now.
                void Place(GameObject go)
                {
                    go.transform.localPosition = res.AxleLocal;
                    go.transform.localRotation = res.MeshFromAxle.rotation;
                    go.transform.localScale = res.MeshFromAxle.lossyScale;
                }
            }

            Loader.Log($"Built cranks on {wheels.Count} driver meshes (the stock frame is bent out to |x| < {wheels[0].res.OutboardLimit:F3}), textures {(FrameTextures.Enabled ? "generated" : "stock texel")}");
        }

        private static (float, float) Span(float side, float absX0, float absX1) => side > 0 ? (absX0, absX1) : (-absX1, -absX0);

        /// Hex bolt head (or nut) along X: at (y, z) in the frame, or at radius r and angle deg about the axle
        /// (crank parts, angle from +Y towards +Z).
        private static void Bolt(PartBuilder pb, float side, float absX0, float absX1, float y, float z, float radius)
        {
            // Hex head with a rounded crown standing on it, so the head reads at a distance.
            float step = Mathf.Min(0.003f, 0.3f * (absX1 - absX0));
            AddCylinder(pb, side, absX0, absX1 - step, y, z, radius, 0, 6, 0f);
            AddCylinder(pb, side, absX1 - step - 0.001f, absX1, y, z, 0.65f * radius, 0, 8, 0f);
        }

        private static void BoltPolar(PartBuilder pb, float side, float absX0, float absX1, float r, float deg, float radius)
        {
            float a = deg * Mathf.Deg2Rad;
            Bolt(pb, side, absX0, absX1, r * Mathf.Cos(a), r * Mathf.Sin(a), radius);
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

        private static void AddCylinder(PartBuilder pb, float side, float absX0, float absX1, float y, float z, float radius, int sub, int segments = 32, float phaseDeg = 0f)
        {
            if (side > 0) pb.AddCylinderX(absX0, absX1, y, z, radius, sub, segments, phaseDeg);
            else pb.AddCylinderX(-absX1, -absX0, y, z, radius, sub, segments, phaseDeg);
        }

        /// Adds a renderer for the generated mesh under `parent`, borrowing materials, layer and
        /// rendering settings from the wheelset renderer.
        private static GameObject Attach(Transform parent, Mesh mesh, MeshFilter source, NarrowResult res, FrameBender.FramePaint paint)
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
                mr.sharedMaterials = new[] { FrameTextures.MaterialFor(paint?.Material ?? Pick(res.PaintSub)), Pick(res.SteelSub) };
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
