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

            // Cranks: children of each wheelset's LOD0 transform, so they rotate with the wheel. Everything stays
            // inside |x| <= outer - 0.002: the side rods sweep the whole crank face just outboard of it. Detail is
            // made by stepping faces in from there (arm proud of the web, rim proud of the counterweight's face).
            foreach (var (mf, res) in wheels)
            {
                var pb = new PartBuilder(paint?.UV ?? res.PaintUV, res.SteelUV, FrameTextures.Enabled) { Surface = FrameTextures.Surface.Oily };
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
            axles.Sort((a, b) => a.z.CompareTo(b.z));
            float y = ySum / wheels.Count;
            float reach = 0.85f * r0.RMax;

            var frame = new PartBuilder(paint?.UV ?? r0.PaintUV, r0.SteelUV, FrameTextures.Enabled, y - r0.RMax);
            foreach (float side in new[] { -1f, 1f })
                BuildFrameSide(frame, side, frameIn, frameOut, y, zMin, zMax, reach, axles);
            Attach(body, frame.ToMesh("NarrowGauge_OutsideFrame"), wheels[0].mf, r0, paint);

            Loader.Log($"Built outside frame: {axles.Count} axles, z [{zMin:F2},{zMax:F2}], axle y {y:F2}, frame |x| [{frameIn:F3},{frameOut:F3}], textures {(FrameTextures.Enabled ? "generated" : "stock texel")}");
        }

        /// One side of the frame. |x| layers, out from the wheel: the web is recessed between the flanges; flanges,
        /// pedestal jaws and springs come out to xFl; journal boxes, binders and covers nearly to frameOut; bolt
        /// heads at most 4 mm past it (the stock counterweights turn from frameOut + 6 mm).
        private static void BuildFrameSide(PartBuilder pb, float side, float xIn, float xOut, float y, float zMin, float zMax, float reach, List<Vector3> axles)
        {
            float xFl = xOut - 0.008f;
            float xWeb = Mathf.Max(xIn + 0.02f, xOut - 0.025f);
            float zEnd0 = zMin - reach, zEnd1 = zMax + reach;
            float tz0 = Mathf.Max(zMin - 0.30f, zEnd0 + 0.05f);
            float tz1 = Mathf.Min(zMax + 0.30f, zEnd1 - 0.05f);
            const float Bev = 0.01f;

            pb.Surface = FrameTextures.Surface.Paint;
            // Web, top and bottom flanges between the tapered ends.
            Bevel(pb, side, xIn, xWeb, y - 0.08f, y + 0.20f, tz0, tz1, 0.006f);
            Bevel(pb, side, xIn, xFl, y + 0.20f, y + 0.26f, tz0, tz1, Bev);
            Bevel(pb, side, xIn, xFl, y - 0.13f, y - 0.08f, tz0, tz1, Bev);
            // Ends: the bottom sweeps up to the end of the frame.
            Prism(pb, side, xIn, xFl, new[] { new Vector2(tz1, y - 0.13f), new Vector2(zEnd1, y + 0.08f), new Vector2(zEnd1, y + 0.26f), new Vector2(tz1, y + 0.26f) });
            Prism(pb, side, xIn, xFl, new[] { new Vector2(tz0, y - 0.13f), new Vector2(tz0, y + 0.26f), new Vector2(zEnd0, y + 0.26f), new Vector2(zEnd0, y + 0.08f) });

            // Bolt rows along the flanges (the bottom one stops at the pedestals).
            for (float z = tz0 + 0.06f; z <= tz1 - 0.06f + 1e-4f; z += 0.16f)
            {
                Bolt(pb, side, xFl - 0.002f, xFl + 0.010f, y + 0.23f, z, 0.016f);
                bool clear = true;
                foreach (Vector3 a in axles) if (Mathf.Abs(z - a.z) < 0.30f) clear = false;
                if (clear) Bolt(pb, side, xFl - 0.002f, xFl + 0.010f, y - 0.105f, z, 0.016f);
            }

            foreach (Vector3 a in axles)
            {
                pb.Surface = FrameTextures.Surface.Paint;
                // Pedestal jaws either side of the journal box, two bolts each.
                foreach (float s in new[] { -1f, 1f })
                {
                    float z0 = a.z + s * 0.17f, z1 = a.z + s * 0.24f;
                    Bevel(pb, side, xIn, xFl, a.y - 0.31f, y - 0.08f, Mathf.Min(z0, z1), Mathf.Max(z0, z1), 0.008f);
                    foreach (float by in new[] { a.y - 0.24f, a.y - 0.12f })
                        Bolt(pb, side, xFl - 0.002f, xFl + 0.008f, by, a.z + s * 0.205f, 0.012f);
                }
                // Pedestal binder across the bottom of the jaws.
                Bevel(pb, side, xIn, xOut - 0.004f, a.y - 0.36f, a.y - 0.30f, a.z - 0.27f, a.z + 0.27f, 0.008f);
                foreach (float s in new[] { -1f, 1f })
                    Bolt(pb, side, xOut - 0.006f, xOut + 0.003f, a.y - 0.33f, a.z + s * 0.205f, 0.02f);

                // Journal box, its bolted cover (the axle comes through it to the crank) and the oil lid on top.
                pb.Surface = FrameTextures.Surface.Oily;
                Bevel(pb, side, xIn + 0.005f, xOut - 0.004f, a.y - 0.26f, a.y + 0.17f, a.z - 0.155f, a.z + 0.155f, 0.012f);
                Bevel(pb, side, xOut - 0.008f, xOut + 0.001f, a.y - 0.22f, a.y + 0.13f, a.z - 0.125f, a.z + 0.125f, 0.005f);
                foreach (float by in new[] { a.y - 0.19f, a.y + 0.10f })
                    foreach (float s in new[] { -1f, 1f })
                        Bolt(pb, side, xOut, xOut + 0.004f, by, a.z + s * 0.10f, 0.014f);
                Bevel(pb, side, xIn + 0.02f, xOut - 0.012f, a.y + 0.17f, a.y + 0.20f, a.z - 0.06f, a.z + 0.06f, 0.008f);
            }

            // Leaf springs over the frame at each axle, hung at the ends, with equalizers between neighbours.
            pb.Surface = FrameTextures.Surface.Paint;
            float spacing = float.MaxValue;
            for (int i = 1; i < axles.Count; i++) spacing = Mathf.Min(spacing, axles[i].z - axles[i - 1].z);
            float len = Mathf.Min(0.80f, axles.Count > 1 ? 0.70f * spacing : 0.80f);
            const int Leaves = 6; const float LeafT = 0.013f;
            float sx0 = xIn + 0.012f, sx1 = xFl - 0.010f;
            float leafBase = y + 0.265f;
            foreach (Vector3 a in axles)
            {
                for (int k = 0; k < Leaves; k++)
                {
                    float l = len * (1f - k * 0.13f) * 0.5f;
                    float yb = leafBase + (Leaves - 1 - k) * LeafT; // longest on top
                    Bevel(pb, side, sx0, sx1, yb, yb + LeafT - 0.001f, a.z - l, a.z + l, 0.003f);
                }
                Bevel(pb, side, sx0 - 0.006f, sx1 + 0.006f, leafBase - 0.008f, leafBase + Leaves * LeafT + 0.012f, a.z - 0.05f, a.z + 0.05f, 0.006f);
                foreach (float s in new[] { -1f, 1f })
                {
                    float zh = a.z + s * (len * 0.5f - 0.02f);
                    Bevel(pb, side, sx0 + 0.008f, sx1 - 0.008f, y + 0.24f, leafBase + Leaves * LeafT + 0.015f, zh - 0.012f, zh + 0.012f, 0.004f);
                }
            }
            for (int i = 1; i < axles.Count; i++)
            {
                float zs = axles[i - 1].z + len * 0.5f - 0.04f, ze = axles[i].z - len * 0.5f + 0.04f;
                if (ze <= zs) continue;
                Bevel(pb, side, sx0 + 0.004f, sx1 - 0.004f, y + 0.268f, y + 0.30f, zs, ze, 0.006f);
                float mid = 0.5f * (zs + ze);
                Bevel(pb, side, sx0 + 0.008f, sx1 - 0.008f, y + 0.25f, y + 0.31f, mid - 0.03f, mid + 0.03f, 0.005f);
            }
        }

        private static (float, float) Span(float side, float absX0, float absX1) => side > 0 ? (absX0, absX1) : (-absX1, -absX0);

        private static void Bevel(PartBuilder pb, float side, float absX0, float absX1, float y0, float y1, float z0, float z1, float bevel)
        {
            var (x0, x1) = Span(side, absX0, absX1);
            pb.AddBevelBox(new Vector3(x0, y0, z0), new Vector3(x1, y1, z1), bevel, 0);
        }

        private static void Prism(PartBuilder pb, float side, float absX0, float absX1, Vector2[] zy)
        {
            var (x0, x1) = Span(side, absX0, absX1);
            pb.AddPrismX(x0, x1, zy, 0);
        }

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
