using System;
using System.Collections.Generic;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// The An-17: the T-17 without its front driver has a hole ahead of its drivers (a player, 2027-01-01: "something
    /// about the wheel spacing"), so the front one (the T-17's middle, main driver) slides forward. Runs after
    /// FrontDriverRemover and before the frame bend, which then finds the wheels where they are now.
    ///
    /// The Drivers clip turns the axle and never moves it, so it is moved once. What goes along:
    ///   side rods        hang from the main crank pin: stretched between the two pins
    ///   main rod         hangs from the crosshead and is aimed at the crank pin by the clip: shortened, and aimed again
    ///                    each frame (LateUpdate, after the animation)
    ///   eccentric rods   likewise, from the link's pins to the eccentrics
    ///   frame, springs   the axle's pieces go with it and the rails stretch or shorten between (Shift)
    ///   brakes           the shoes' and hangers' bones, and the pull rod stretches
    internal sealed class DriverSlide : MonoBehaviour
    {
        /// How far the front driver goes forward, metres (author's pick, 2027-01-01, over 0.80 with the rear one 0.35 forward).
        /// Scripts/Data.rl has the wheelbase this makes.
        private const float Front = 0.40f;

        // T-17, body space, metres: the axles, and how far the front one's springs and pedestals reach. Ahead of FixedZ (the
        // front rail's splice) and behind the rear axle's own springs nothing moves.
        private const float FrontZ = 0.579f, RearZ = -2.179f, Reach = 0.55f, FixedZ = 2.40f;

        /// How far the frame at z goes forward.
        internal static float Shift(float z) => z > FrontZ
            ? Front * Mathf.InverseLerp(FixedZ, FrontZ + Reach, z)
            : Front * Mathf.InverseLerp(RearZ + Reach, FrontZ - Reach, z);

        private sealed class Moved { public Transform T; public Vector3 By, Last; }
        private sealed class Rod { public Transform Pivot, Target; public float Axis; }
        private readonly List<Moved> _moved = new List<Moved>();
        private readonly List<Rod> _rods = new List<Rod>();
        private static readonly Dictionary<Mesh, Mesh> Cache = new Dictionary<Mesh, Mesh>();

        internal static void Apply(Transform body)
        {
            var named = new Dictionary<string, Transform>();
            Transform rig = null;
            foreach (Transform t in body.GetComponentsInChildren<Transform>(includeInactive: true))
            {
                if (t.name.StartsWith("Driversnstuff_", StringComparison.Ordinal) && !named.ContainsKey(t.name)) named[t.name] = t;
                if (rig == null && t.name == "Brake Rig") rig = t;
            }
            Transform Get(string n) => named.TryGetValue("Driversnstuff_" + n, out Transform t) ? t : null;
            Transform main = Get("002");
            // Rod's pivot, and what it points at on the main axle.
            var pairs = new[] { ("009_L", "003_L"), ("009_R", "003_R"), ("013_L", "005_L"), ("014_L", "004_L"), ("013_R", "004_R"), ("014_R", "005_R") };
            if (main == null || Array.Exists(pairs, p => Get(p.Item1) == null || Get(p.Item2) == null))
            { Loader.LogError("Driver slide: the T-17's running gear isn't as expected; drivers left in place"); return; }

            Transform gear = main.parent;
            var slide = gear.gameObject.AddComponent<DriverSlide>();
            Vector3 At(Transform t) => body.InverseTransformPoint(t.position);
            int rods = 0, frames = 0, brakes = 0;

            foreach (var (pivotName, targetName) in pairs)
            {
                Transform pivot = Get(pivotName), target = Get(targetName);
                Vector3 from = At(pivot), to = At(target);
                from.x = to.x = 0f;
                Vector3 along = (to - from).normalized;
                float length = (to - from).magnitude, cut = length - (to + new Vector3(0f, 0f, Front) - from).magnitude;
                float near = 0.30f, far = length - 0.35f; // the ends keep their shape
                foreach (MeshFilter mf in pivot.GetComponentsInChildren<MeshFilter>(includeInactive: true))
                    if (Edit(body, mf, (p, _) => -along * cut * Mathf.InverseLerp(near, far, Vector3.Dot(new Vector3(0f, p.y, p.z) - from, along)))) rods++;
                Vector3 axis = pivot.InverseTransformPoint(target.position);
                slide._rods.Add(new Rod { Pivot = pivot, Target = target, Axis = Angle(axis) });
            }
            // Side rods: the front end moves with the main axle, the rear pin stays at the rear axle's.
            foreach (string n in new[] { "003_L", "003_R" })
            {
                Transform pin = Get(n);
                float z1 = At(pin).z, z0 = z1 - (FrontZ - RearZ);
                foreach (MeshFilter mf in pin.GetComponentsInChildren<MeshFilter>(includeInactive: true))
                    if (Edit(body, mf, (p, _) => new Vector3(0f, 0f, -Front * Mathf.InverseLerp(z1 - 0.25f, z0 + 0.25f, p.z)))) rods++;
            }

            foreach (MeshFilter mf in body.GetComponentsInChildren<MeshFilter>(includeInactive: true))
            {
                if (mf.transform.IsChildOf(gear) || rig != null && mf.transform.IsChildOf(rig)) continue;
                if (mf.sharedMesh == null || mf.sharedMesh.vertexCount == 0) continue;
                WheelsetNarrower.GetBodyBounds(body, mf, out Vector3 lo, out Vector3 hi);
                if (lo.y > 1.35f || lo.z > FixedZ || hi.z < RearZ) continue;
                if (Edit(body, mf, (p, b) =>
                {
                    float a0 = Mathf.Min(Mathf.Abs(b.min.x), Mathf.Abs(b.max.x)), a1 = Mathf.Max(Mathf.Abs(b.min.x), Mathf.Abs(b.max.x));
                    if (b.min.x * b.max.x <= 0f) return Vector3.zero;
                    if (a0 > 0.42f && a1 < 0.70f && b.min.y > 0.30f && b.max.y < 1.45f && b.min.z > -3.3f && b.max.z < 3.15f)
                        return new Vector3(0f, 0f, Shift(b.size.z < 0.65f ? b.center.z : p.z)); // short pieces keep their shape
                    return Vector3.zero;
                })) frames++;
            }

            if (rig != null)
            {
                // Shoes and hangers hang from bones of their own; the pull rod along the bottom stretches.
                var moving = new List<Transform>();
                foreach (Transform t in rig.GetComponentsInChildren<Transform>(includeInactive: true))
                    if (t.name == "Bone.008" || t.name == "Bone.009") { moving.Add(t); slide.Move(body, t, Front); brakes++; }
                foreach (MeshFilter mf in rig.GetComponentsInChildren<MeshFilter>(includeInactive: true))
                    if (!moving.Exists(t => mf.transform.IsChildOf(t)))
                        Edit(body, mf, (p, b) => b.max.y < 0.35f && b.size.z > 0.8f ? new Vector3(0f, 0f, Shift(p.z)) : Vector3.zero);
            }

            slide.Move(body, main, Front);
            slide.LateUpdate();
            Loader.Log($"Driver slide: front driver {Front:F2} m forward; {rods} rod meshes, {frames} frame meshes, {brakes} brake bones");
        }

        private void Move(Transform body, Transform t, float by)
        {
            Vector3 v = t.parent.InverseTransformVector(body.TransformVector(new Vector3(0f, 0f, by)));
            t.localPosition += v;
            _moved.Add(new Moved { T = t, By = v, Last = t.localPosition });
        }

        private void LateUpdate()
        {
            // In case a clip writes a position: then it is the stock one again.
            foreach (Moved m in _moved)
                if (m.T != null && (m.T.localPosition - m.Last).sqrMagnitude > 1e-8f) { m.T.localPosition += m.By; m.Last = m.T.localPosition; }
            foreach (Rod r in _rods)
            {
                if (r.Pivot == null || r.Target == null) continue;
                Vector3 to = r.Pivot.parent.InverseTransformPoint(r.Target.position) - r.Pivot.localPosition;
                r.Pivot.localRotation = Quaternion.AngleAxis(Angle(to) - r.Axis, Vector3.right);
            }
        }

        /// About +x, from +y towards +z, as Quaternion.AngleAxis(.., right) turns.
        private static float Angle(Vector3 v) => Mathf.Atan2(v.z, v.y) * Mathf.Rad2Deg;

        /// Moves a mesh's vertices: move(position, bounds of its island), both in body space, gives the offset.
        internal static bool Edit(Transform body, MeshFilter mf, Func<Vector3, Bounds, Vector3> move)
        {
            Mesh src = mf.sharedMesh;
            if (src == null || src.vertexCount == 0) return false;
            if (!Cache.TryGetValue(src, out Mesh result))
            {
                try
                {
                    RawMesh raw = RawMesh.Read(src);
                    int n = raw.VertexCount, moved = 0;
                    Matrix4x4 m = WheelsetNarrower.BodyFromMesh(body, mf), inv = m.inverse;
                    var local = new Vector3[n]; var p = new Vector3[n];
                    for (int i = 0; i < n; i++) { local[i] = raw.GetPosition(i); p[i] = m.MultiplyPoint3x4(local[i]); }
                    int[] island = WheelsetNarrower.FindIslands(local, raw.GetTriangles());
                    var box = new Dictionary<int, Bounds>();
                    for (int i = 0; i < n; i++)
                    {
                        if (box.TryGetValue(island[i], out Bounds b)) { b.Encapsulate(p[i]); box[island[i]] = b; }
                        else box[island[i]] = new Bounds(p[i], Vector3.zero);
                    }
                    for (int i = 0; i < n; i++)
                    {
                        Vector3 d = move(p[i], box[island[i]]);
                        if (d.sqrMagnitude < 1e-10f) continue;
                        raw.SetPosition(i, local[i] + inv.MultiplyVector(d));
                        moved++;
                    }
                    if (moved > 0)
                    {
                        result = raw.ToMesh(src.name + "_slid");
                        Loader.Log($"  {src.name}: {moved} of {n} verts slid");
                    }
                }
                catch (Exception ex) { Loader.LogError($"{src.name}: could not slide: {ex}"); }
                Cache[src] = result;
            }
            if (result == null) return false;
            mf.sharedMesh = result;
            return true;
        }
    }
}
