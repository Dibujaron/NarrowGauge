using System;
using System.Collections.Generic;
using UnityEngine;

namespace NarrowGaugeKitbash
{
    /// The Cn-28: the G-24 2-6-0 as a 2-8-0 on its own wheelbase, with 44 in drivers instead of 51 (author, 2027-01-01: four of
    /// 51 in leave 2 cm between them and no room for brakes). The front and rear drivers stay; the middle one, the main driver,
    /// goes back to third, and a copy of it goes in as second. Runs before the narrowing, which then
    /// finds four wheelsets like any others.
    ///
    ///   wheels                 the rim comes in, hub and crank pin stay, so the stroke does too; the axles sit that much lower
    ///   main rods, side rods   stretched to the new pins; the side rods get a fourth eye
    ///   eccentrics             on the second axle, as on the game's own C-25: the rods to them only get shorter, and the third
    ///                          axle needs no room for them
    ///   rocker, reverse shaft  the second wheel stands where they crossed it: both go forward into the gap behind the first
    ///   frame                  the middle axle's pedestal, box and spring move back with it and are copied for the second; the
    ///                          bars between are cut and laid again (Frame)
    ///   brakes                 the shoes go in to the smaller rims; the middle ones go to the second axle, and a copy to the third
    ///   sand pipe              the foot of the one behind the old middle driver goes with the third wheel
    ///
    /// All figures are the G-24's, body space, metres. Rods that the Drivers clip aims at the old pins are aimed again each frame.
    internal sealed class FourthDriver : MonoBehaviour
    {
        internal const string Cn28 = "dibujaron/ls-280-cn28";

        private const float FrontZ = 2.083f, RearZ = -1.966f;   // the axles, with the main one at 0
        private const float AxleY = 0.640f;
        private const float Second = 0.733f, Third = -0.616f;   // where the two middle ones go, from the old one at 0: evenly spaced
        private const float Sink = (51f - 44f) * 0.0254f / 2f;  // the wheels' radius is this much less, and the axles this much lower
        private const float RimR = 0.652f, HubR = 0.400f;       // stock flange; within HubR nothing changes (the pins are at 0.33)
        private const float Rocker = 0.130f;                    // the rocker shaft (1.272), into the gap between the first two wheels
        private const float Lift = 0.360f;                      // the reverse shaft (0.871), higher up in the same gap
        private const float SidePinX = 1.02f;                   // the side rods' pins end here; the main pin goes on to 1.21

        private sealed class Moved { public Transform T; public Vector3 By, Last; }
        private sealed class Aim { public Transform Pivot, Target; public Vector3 Dir; }
        private sealed class Twin { public Transform T, Of; public Vector3 By; }
        private readonly List<Twin> _twins = new List<Twin>();
        private readonly List<Moved> _moved = new List<Moved>();
        private readonly List<Aim> _aims = new List<Aim>();
        private Transform _main, _second;

        private static readonly Dictionary<(Mesh, string), Mesh> Cache = new Dictionary<(Mesh, string), Mesh>();

        /// Returns the renderers it added.
        internal static List<Renderer> Apply(Transform body)
        {
            var added = new List<Renderer>();
            Transform main = null;
            foreach (Transform t in body.GetComponentsInChildren<Transform>(includeInactive: true))
                if (t.name == "Drivers_01") { main = t; break; }
            Transform gear = main != null ? main.parent : null, engine = gear != null ? gear.parent : null;
            var missing = new List<string>();
            Transform Get(Transform from, string path)
            {
                Transform t = from != null ? from.Find(path) : null;
                if (t == null) missing.Add(path);
                return t;
            }
            var rods = new List<(Transform main, Transform mainPin, Transform side, Transform rocker, Transform ecc1, Transform ecc2, Transform pin1, Transform pin2, Transform valve, Transform arm)>();
            foreach (string s in new[] { "_L", "_R" })
            {
                string link = "Rods_07" + s + "/Rods_08" + s;
                rods.Add((Get(gear, "Rods_04" + s + "/Rods_05" + s), Get(main, "Rods_01" + s), Get(gear, s == "_L" ? "Bone.003" : "Bone.002"), Get(gear, "Rods_07" + s),
                          Get(gear, link + "/Rods_09" + s), Get(gear, link + "/Rods_10" + s), Get(main, "Rods_02" + s), Get(main, "Rods_03" + s),
                          Get(gear, "Rods_12" + s + "/Rods_13" + s), Get(gear, "Rods_07" + s + "/Rods_11" + s)));
            }
            Transform hangerR = Get(gear, "Bone"), hangerL = Get(gear, "Bone.001");
            Transform reverse = Get(engine, "Reverser/Bone.001"), reach = Get(engine, "Reverser/Bone.001/Bone.002");
            Transform shoes = Get(engine, "Brake Rigging/Bone/Bone.003/Bone.005"), hanger = Get(engine, "Brake Rigging/Bone.012"), beams = Get(engine, "Brake Rigging/Bone/Bone.003");
            Transform frontShoes = Get(engine, "Brake Rigging/Bone/Bone.003/Bone.006"), frontHanger = Get(engine, "Brake Rigging/Bone.010");
            Transform frontAxle = Get(gear, "Bone.004"), rearAxle = Get(gear, "Bone.005");
            Transform rearShoes = Get(engine, "Brake Rigging/Bone/Bone.003/Bone.004"), rearHanger = Get(engine, "Brake Rigging/Bone.007");
            if (missing.Count > 0)
            {
                Loader.LogError("Fourth driver: the G-24's running gear isn't as expected, so it stays a 2-6-0; missing " + string.Join(", ", missing));
                return added;
            }

            Vector3 At(Transform t) => body.InverseTransformPoint(t.position);
            var gearbox = gear.gameObject.AddComponent<FourthDriver>();
            Vector3 second = new Vector3(0f, -Sink, Second), third = new Vector3(0f, -Sink, Third), sunk = new Vector3(0f, -Sink, 0f), rocker = new Vector3(0f, 0f, Rocker), lift = new Vector3(0f, 0f, Lift);

            // The second axle: a copy of the main one with its eccentrics; the main one loses them.
            var axle = new GameObject("NarrowGauge_Drivers_02").transform;
            axle.SetParent(gear, worldPositionStays: false);
            axle.localPosition = main.localPosition; axle.localRotation = main.localRotation; axle.localScale = main.localScale;
            gearbox._main = main; gearbox._second = axle;
            Transform Pin(Transform like)
            {
                var t = new GameObject("NarrowGauge_" + like.name).transform;
                t.SetParent(axle, worldPositionStays: false);
                t.localPosition = like.localPosition;
                return t;
            }
            var eccentrics = new List<(Transform rod, Transform oldPin, Transform pin)>();
            foreach (var r in rods) { eccentrics.Add((r.ecc1, r.pin1, Pin(r.pin1))); eccentrics.Add((r.ecc2, r.pin2, Pin(r.pin2))); }
            foreach (Transform child in main)
            {
                MeshFilter mf = child.GetComponent<MeshFilter>();
                if (mf == null || mf.sharedMesh == null) continue;
                Mesh src = mf.sharedMesh;
                Matrix4x4 m = WheelsetNarrower.BodyFromMesh(body, mf);
                GameObject copy = Instantiate(child.gameObject, axle, false);
                copy.name = child.name + "_2";
                copy.GetComponent<MeshFilter>().sharedMesh = Cached(src, "second", () => Wheelset(src, m, true));
                mf.sharedMesh = Cached(src, "third", () => Wheelset(src, m, false));
                Renderer from = child.GetComponent<Renderer>(), to = copy.GetComponent<Renderer>();
                if (from == null || to == null) continue;
                added.Add(to);
                JoinLod(from, to);
            }

            foreach (var (end, z) in new[] { (frontAxle, FrontZ), (rearAxle, RearZ) })
                foreach (MeshFilter mf in end.GetComponentsInChildren<MeshFilter>(includeInactive: true))
                {
                    // With bounds of its own size: the narrowing knows a wheelset by them.
                    Mesh src = mf.sharedMesh;
                    if (src == null || src.vertexCount == 0) continue;
                    Matrix4x4 m = WheelsetNarrower.BodyFromMesh(body, mf);
                    int tyre = PaintTyre(mf.GetComponent<Renderer>());
                    mf.sharedMesh = Cached(src, "rim", () => Smaller(src, m, z, tyre));
                }

            // Rods: reshaped where they are, then hung on their new pins.
            foreach (var r in rods)
            {
                gearbox.Stretch(body, r.main, r.mainPin, r.mainPin, Vector3.zero, third, 0.45f, 0.60f);
                gearbox.Stretch(body, r.valve, r.arm, r.arm, Vector3.zero, rocker, 0.25f, 0.25f);
                float pin = At(r.side).z;
                foreach (MeshFilter mf in r.side.GetComponentsInChildren<MeshFilter>(includeInactive: true))
                {
                    Mesh src = mf.sharedMesh;
                    if (src == null) continue;
                    Matrix4x4 m = WheelsetNarrower.BodyFromMesh(body, mf);
                    mf.sharedMesh = Cached(src, "rod", () => SideRod(src, m, pin));
                }
            }
            foreach (var (rod, oldPin, pin) in eccentrics) gearbox.Stretch(body, rod, oldPin, pin, rocker, second, 0.12f, 0.42f);
            // The reach rod's cab end stays where it is.
            float front = At(reverse).z - 0.08f, back = At(reach).z;
            foreach (MeshFilter mf in reach.GetComponentsInChildren<MeshFilter>(includeInactive: true))
                DriverSlide.Edit(body, mf, (p, _) => -lift * Mathf.InverseLerp(front, back, p.z));

            foreach (MeshFilter mf in engine.GetComponentsInChildren<MeshFilter>(includeInactive: true))
            {
                Mesh src = mf.sharedMesh;
                if (src == null || !src.name.StartsWith("Engine_LOD", StringComparison.Ordinal)) continue;
                Matrix4x4 m = WheelsetNarrower.BodyFromMesh(body, mf);
                mf.sharedMesh = Cached(src, "frame", () => Frame(src, m));
            }

            gearbox.Move(body, axle, second);
            gearbox.Move(body, main, third);
            gearbox.Move(body, frontAxle, sunk);
            gearbox.Move(body, rearAxle, sunk);
            foreach (var r in rods) gearbox.Move(body, r.rocker, rocker);
            gearbox.Move(body, hangerL, rocker);
            gearbox.Move(body, hangerR, rocker);
            gearbox.Move(body, reverse, lift);
            // Every shoe goes in to the smaller rim, and half as far down, which keeps the rigging clear of the rails.
            Vector3 shoe = new Vector3(0f, -Sink / 2f, -Sink), toSecond = shoe + new Vector3(0f, 0f, Second);
            var middle = new List<Transform> { shoes, hanger };
            foreach (Transform t in new[] { frontShoes, frontHanger, rearShoes, rearHanger }) gearbox.Move(body, t, shoe);
            foreach (Transform t in beams)
            {
                if (t.name.StartsWith("Frame_05", StringComparison.Ordinal)) middle.Add(t);
                if (t.name.StartsWith("Frame_04", StringComparison.Ordinal) || t.name.StartsWith("Frame_06", StringComparison.Ordinal)) gearbox.Move(body, t, shoe);
                // The pull rod goes down with them, but for its end at the brake cylinder's lever.
                if (t.name.StartsWith("Frame_08", StringComparison.Ordinal))
                    foreach (MeshFilter mf in t.GetComponentsInChildren<MeshFilter>(includeInactive: true))
                        DriverSlide.Edit(body, mf, (p, _) => new Vector3(0f, -Sink / 2f * Mathf.InverseLerp(-2.6f, -1.6f, p.z), 0f));
            }
            foreach (Transform t in middle)
            {
                Transform copy = Instantiate(t.gameObject, t.parent, false).transform;
                copy.name = t.name + "_2";
                Renderer[] from = t.GetComponentsInChildren<Renderer>(includeInactive: true), to = copy.GetComponentsInChildren<Renderer>(includeInactive: true);
                for (int i = 0; i < from.Length && i < to.Length; i++) { added.Add(to[i]); JoinLod(from[i], to[i]); }
                gearbox.Move(body, t, toSecond);
                gearbox._twins.Add(new Twin { T = copy, Of = t, By = t.parent.InverseTransformVector(body.TransformVector(new Vector3(0f, 0f, Third - Second))) });
            }
            gearbox.LateUpdate();
            Loader.Log($"Fourth driver: 44 in drivers at {FrontZ:F2}, {Second:F2}, {Third:F2}, {RearZ:F2}; {added.Count} renderers added");
            return added;
        }

        /// How far a point of a wheel goes in, for a wheel on an axle at z.
        private static Vector3 Rim(Vector3 p, float z)
        {
            Vector3 from = new Vector3(0f, p.y - AxleY, p.z - z);
            float r = from.magnitude;
            return r <= HubR ? Vector3.zero : -from / r * Sink * (r - HubR) / (RimR - HubR);
        }

        private static Mesh Cached(Mesh src, string what, Func<Mesh> make)
        {
            if (!Cache.TryGetValue((src, what), out Mesh m) || m == null)
            {
                try { m = make(); }
                catch (Exception ex) { Loader.LogError($"Fourth driver: {src.name} ({what}): {ex}"); m = src; }
                Cache[(src, what)] = m;
            }
            return m;
        }

        /// Shows the copy at the same distances as the original.
        private static void JoinLod(Renderer from, Renderer to)
        {
            LODGroup group = from.GetComponentInParent<LODGroup>(includeInactive: true);
            if (group == null) return;
            LOD[] lods = group.GetLODs();
            bool found = false;
            for (int i = 0; i < lods.Length; i++)
            {
                if (Array.IndexOf(lods[i].renderers, from) < 0) continue;
                var list = new List<Renderer>(lods[i].renderers) { to };
                lods[i].renderers = list.ToArray();
                found = true;
            }
            if (found) group.SetLODs(lods);
        }

        /// Makes a rod fit between its pivot and its pin once those have moved (by pivotBy and pinBy), and keeps it aimed there.
        /// The ends, near from the pivot and far from the pin, keep their shape.
        private void Stretch(Transform body, Transform pivot, Transform oldPin, Transform pin, Vector3 pivotBy, Vector3 pinBy, float near, float far)
        {
            Vector3 from = body.InverseTransformPoint(pivot.position), to = body.InverseTransformPoint(oldPin.position);
            from.x = to.x = 0f;
            Vector3 along = (to - from).normalized;
            float length = (to - from).magnitude, longer = (to + pinBy - from - pivotBy).magnitude - length;
            foreach (MeshFilter mf in pivot.GetComponentsInChildren<MeshFilter>(includeInactive: true))
                DriverSlide.Edit(body, mf, (p, _) => along * longer * Mathf.InverseLerp(near, length - far, Vector3.Dot(new Vector3(0f, p.y, p.z) - from, along)));
            _aims.Add(new Aim { Pivot = pivot, Target = pin, Dir = pivot.InverseTransformDirection(body.TransformDirection(along)) });
        }

        private void Move(Transform body, Transform t, Vector3 by)
        {
            Vector3 v = t.parent.InverseTransformVector(body.TransformVector(by));
            t.localPosition += v;
            _moved.Add(new Moved { T = t, By = v, Last = t.localPosition });
        }

        private void LateUpdate()
        {
            // In case a clip writes a position: then it is the stock one again.
            foreach (Moved m in _moved)
                if (m.T != null && (m.T.localPosition - m.Last).sqrMagnitude > 1e-8f) { m.T.localPosition += m.By; m.Last = m.T.localPosition; }
            foreach (Twin t in _twins)
                if (t.T != null && t.Of != null) { t.T.localPosition = t.Of.localPosition + t.By; t.T.localRotation = t.Of.localRotation; }
            if (_main != null && _second != null) _second.localRotation = _main.localRotation;
            foreach (Aim a in _aims)
            {
                if (a.Pivot == null || a.Target == null) continue;
                // Within the plane of the wheels: the pin's own side to side offset doesn't count.
                Vector3 across = transform.parent.right, to = Vector3.ProjectOnPlane(a.Target.position - a.Pivot.position, across);
                Vector3 now = Vector3.ProjectOnPlane(a.Pivot.TransformDirection(a.Dir), across);
                a.Pivot.rotation = Quaternion.AngleAxis(Vector3.SignedAngle(now, to, across), across) * a.Pivot.rotation;
            }
        }

        // ---- meshes ----

        /// A mesh being reworked, in body space.
        private sealed class Work
        {
            public readonly RawMesh Raw;
            public readonly int N0;
            public readonly Vector3[] Local;
            public readonly List<Vector3> Pos;
            public readonly List<int> Island;
            public readonly List<(int a, int b, float t)> Recipes = new List<(int a, int b, float t)>();
            public readonly List<int>[] Tris;
            public readonly Dictionary<int, Bounds> Box = new Dictionary<int, Bounds>();
            private List<int> _recolour;
            private static readonly Vector2 TyrePaint = new Vector2(0.2f, 0.5f);    // in the middle of the other tyres' patch
            private readonly Mesh _src;
            private readonly Matrix4x4 _toMesh;

            public Work(Mesh src, Matrix4x4 bodyFromMesh)
            {
                _src = src; _toMesh = bodyFromMesh.inverse;
                Raw = RawMesh.Read(src);
                N0 = Raw.VertexCount;
                Local = new Vector3[N0];
                Pos = new List<Vector3>(N0 + N0 / 4);
                for (int v = 0; v < N0; v++) { Local[v] = Raw.GetPosition(v); Pos.Add(bodyFromMesh.MultiplyPoint3x4(Local[v])); }
                Island = new List<int>(WheelsetNarrower.FindIslands(Local, Raw.GetTriangles()));
                for (int v = 0; v < N0; v++)
                {
                    if (Box.TryGetValue(Island[v], out Bounds b)) { b.Encapsulate(Pos[v]); Box[Island[v]] = b; }
                    else Box[Island[v]] = new Bounds(Pos[v], Vector3.zero);
                }
                Tris = Raw.GetSubMeshTriangles();
            }

            /// A copy of a vertex, at another place.
            public int Copy(int v, Vector3 at)
            {
                Recipes.Add((v, v, 0f));
                Pos.Add(at);
                Island.Add(Island[v]);
                return Pos.Count - 1;
            }

            /// Shows a submesh in the other tyres' paint (PaintTyre); -1 for none.
            public void PaintFaces(int tyre)
            {
                if (tyre < 0 || tyre >= Tris.Length || Tris[tyre] == null) return;
                var faces = new Dictionary<int, int>();
                for (int i = 0; i < Tris[tyre].Count; i++)
                {
                    int v = Tris[tyre][i];
                    if (!faces.TryGetValue(v, out int k)) faces[v] = k = Copy(v, Pos[v]); // other submeshes may use the vertex too
                    Tris[tyre][i] = k;
                }
                _recolour = new List<int>(faces.Values);
            }

            public Mesh Build(string suffix)
            {
                Raw.AppendVertices(Recipes);
                if (_recolour != null) foreach (int v in _recolour) Raw.SetUV0(v, TyrePaint);
                Vector3 lo = Vector3.positiveInfinity, hi = Vector3.negativeInfinity;
                for (int v = 0; v < Pos.Count; v++)
                {
                    Vector3 l = _toMesh.MultiplyPoint3x4(Pos[v]);
                    Raw.SetPosition(v, l);
                    lo = Vector3.Min(lo, l); hi = Vector3.Max(hi, l);
                }
                Raw.SetSubMeshTriangles(Tris);
                return Raw.ToMesh(_src.name + suffix, bounds: new Bounds((lo + hi) / 2f, hi - lo));
            }
        }

        /// The same for the Gn-24, whose wheels are otherwise as stock (author, 2027-01-01; the game's own G-24 is left alone).
        internal static void PaintTyres(Transform body)
        {
            foreach (MeshFilter mf in body.GetComponentsInChildren<MeshFilter>(includeInactive: true))
            {
                Mesh src = mf.sharedMesh;
                if (src == null || !src.name.StartsWith("Driversnstuff_05_LOD", StringComparison.Ordinal)) continue;
                int tyre = PaintTyre(mf.GetComponent<Renderer>());
                if (tyre < 0) continue;
                mf.sharedMesh = Cached(src, "tyre", () =>
                {
                    var w = new Work(src, WheelsetNarrower.BodyFromMesh(body, mf));
                    w.PaintFaces(tyre);
                    return w.Build("_tyre");
                });
            }
        }

        /// The G-24's rear drivers have bare tread metal on the face of the tyre, where the others have the tyre paint, and next to
        /// three that match it shows (author, 2027-01-01). Gives them the same material, the car's own copy of it, so it takes
        /// the Tires colour like the rest. Returns the submesh, or -1 for wheels that have it right.
        private static int PaintTyre(Renderer r)
        {
            if (r == null) return -1;
            Material[] mats = r.sharedMaterials;
            int bare = Array.FindIndex(mats, x => x != null && x.name.StartsWith("WheelTread-Tires", StringComparison.Ordinal));
            int paint = Array.FindIndex(mats, x => x != null && x.name.StartsWith("Driversnstuff-Tires", StringComparison.Ordinal));
            if (bare < 0 || paint < 0) return -1;
            mats[bare] = mats[paint];
            r.sharedMaterials = mats;
            return bare;
        }

        /// tyre: a submesh to show in the even tone the other tyres have, as its own coordinates are for another texture.
        private static Mesh Smaller(Mesh src, Matrix4x4 m, float z, int tyre)
        {
            var w = new Work(src, m);
            w.PaintFaces(tyre);
            for (int v = 0; v < w.Pos.Count; v++) w.Pos[v] += Rim(w.Pos[v], z);
            return w.Build("_rim");
        }

        /// The main wheelset as second axle (eccentrics, and pins only as long as the side rods need) or as third (no eccentrics).
        private static Mesh Wheelset(Mesh src, Matrix4x4 m, bool second)
        {
            var w = new Work(src, m);
            for (int v = 0; v < w.Pos.Count; v++) w.Pos[v] += Rim(w.Pos[v], 0f);
            if (second)
            {
                for (int v = 0; v < w.Pos.Count; v++)
                {
                    Vector3 p = w.Pos[v];
                    if (Mathf.Abs(p.x) > SidePinX) { p.x = Mathf.Sign(p.x) * SidePinX; w.Pos[v] = p; }
                }
                return w.Build("_second");
            }
            for (int s = 0; s < w.Tris.Length; s++)
                w.Tris[s] = Keep(w.Tris[s], (a, b, c) =>
                {
                    Bounds box = w.Box[w.Island[a]];
                    return !(box.min.x * box.max.x > 0f && Mathf.Max(Mathf.Abs(box.min.x), Mathf.Abs(box.max.x)) < 0.60f);
                });
            return w.Build("_third");
        }

        private static List<int> Keep(List<int> tris, Func<int, int, int, bool> keep)
        {
            if (tris == null) return null;
            var kept = new List<int>(tris.Count);
            for (int i = 0; i + 2 < tris.Count; i += 3)
                if (keep(tris[i], tris[i + 1], tris[i + 2])) { kept.Add(tris[i]); kept.Add(tris[i + 1]); kept.Add(tris[i + 2]); }
            return kept;
        }

        /// The side rods of one side: two pieces, jointed at the main pin (at pin, body z). The joint goes back with the main
        /// axle, the ends stay, and the front eye is copied for the second axle.
        private static Mesh SideRod(Mesh src, Matrix4x4 m, float pin)
        {
            const float eye = 1.85f;
            var w = new Work(src, m);
            int n = w.Pos.Count;
            var copies = new Dictionary<int, int>();
            for (int s = 0; s < w.Tris.Length; s++)
            {
                if (w.Tris[s] == null) continue;
                var more = new List<int>();
                for (int i = 0; i + 2 < w.Tris[s].Count; i += 3)
                {
                    bool all = true;
                    for (int c = 0; c < 3; c++) all &= w.Pos[w.Tris[s][i + c]].z - pin > eye;
                    if (!all) continue;
                    for (int c = 0; c < 3; c++)
                    {
                        int v = w.Tris[s][i + c];
                        if (!copies.TryGetValue(v, out int k)) copies[v] = k = w.Copy(v, w.Pos[v] + new Vector3(0f, 0f, Second - FrontZ));
                        more.Add(k);
                    }
                }
                w.Tris[s].AddRange(more);
            }
            for (int v = 0; v < n; v++)
            {
                Vector3 p = w.Pos[v];
                float z = p.z - pin;
                p.z += Third * (z > 0f ? 1f - Mathf.InverseLerp(0.20f, eye, z) : 1f - Mathf.InverseLerp(-0.35f, -1.75f, z));
                w.Pos[v] = p;
            }
            for (int v = 0; v < w.Pos.Count; v++) w.Pos[v] += new Vector3(0f, -Sink, 0f);
            return w.Build("_four");
        }

        private static float Map(float z, float a0, float a1, float b0, float b1) => b0 + (z - a0) * (b1 - b0) / (a1 - a0);

        /// The frame and what hangs on it, all in one mesh with the boiler and cab.
        private static Mesh Frame(Mesh src, Matrix4x4 m)
        {
            // The bars: [RearEnd, -Half] rails, [-Half, Half] the middle pedestal, [Half, FrontEnd] rails.
            const float half = 0.46f, rearEnd = -1.50f, frontEnd = 1.60f, plain0 = 0.50f, plain1 = 0.95f;
            var w = new Work(src, m);
            int n0 = w.N0, subs = w.Tris.Length;
            bool IsBar(int a, int b, int c)
            {
                Bounds box = w.Box[w.Island[a]];
                if (box.size.z < 6f || box.min.y > 0.5f) return false;
                Vector3 at = (w.Pos[a] + w.Pos[b] + w.Pos[c]) / 3f;
                return Mathf.Abs(at.x) > 0.50f && Mathf.Abs(at.x) < 0.72f && at.y < 1.25f;
            }
            var bars = new List<int>[subs];
            for (int s = 0; s < subs; s++)
            {
                if (w.Tris[s] == null) continue;
                bars[s] = Keep(w.Tris[s], IsBar);
                w.Tris[s] = Keep(w.Tris[s], (a, b, c) => !IsBar(a, b, c));
            }
            var onCut = new List<bool>(new bool[n0]);
            var zone = new FrameBender.Zone { Z0 = rearEnd - 0.1f, Z1 = frontEnd + 0.1f, RampZ = 0.1f, YTop = 1.25f, RampY = 0.1f };
            foreach (float z in new[] { rearEnd, -half, half, plain0, plain1, frontEnd })
                FrameBender.Split(bars, w.Pos, w.Island, onCut, w.Recipes, n0, zone, p => p.z - z, false);

            // Pieces: which move, and which are copied too. Before the copies below, so they count from the stock place.
            var copied = new HashSet<int>();
            var place = new Dictionary<int, Func<Vector3, float>>();
            var boxes = new HashSet<int>();
            int moved = 0;
            foreach (var kv in w.Box)
            {
                Func<Vector3, float> to = Piece(kv.Value, out bool copy);
                if (AxleBox(kv.Value)) boxes.Add(kv.Key);
                if (to == null) continue;
                place[kv.Key] = to; moved++;
                if (copy) copied.Add(kv.Key);
            }
            for (int v = 0; v < n0; v++)
                if (boxes.Contains(w.Island[v])) w.Pos[v] += new Vector3(0f, -Sink / 2f, 0f);
            var twins = new Dictionary<int, int>();
            int Twin(int v)
            {
                if (!twins.TryGetValue(v, out int k)) twins[v] = k = w.Copy(v, w.Pos[v] + new Vector3(0f, 0f, Second));
                return k;
            }
            for (int s = 0; s < subs; s++)
            {
                if (w.Tris[s] == null) continue;
                int count = w.Tris[s].Count;
                for (int i = 0; i + 2 < count; i += 3)
                    if (copied.Contains(w.Island[w.Tris[s][i]]))
                        for (int c = 0; c < 3; c++) w.Tris[s].Add(Twin(w.Tris[s][i + c]));
            }

            // The bars again, each length with its own vertices.
            var laid = new Dictionary<(int, int), int>();
            for (int s = 0; s < subs; s++)
            {
                if (bars[s] == null) continue;
                List<int> list = bars[s];
                void Lay(int i, int length, Func<float, float> z)
                {
                    for (int c = 0; c < 3; c++)
                    {
                        int v = list[i + c];
                        if (!laid.TryGetValue((v, length), out int k)) { Vector3 p = w.Pos[v]; p.z = z(p.z); laid[(v, length)] = k = w.Copy(v, p); }
                        w.Tris[s].Add(k);
                    }
                }
                for (int i = 0; i + 2 < list.Count; i += 3)
                {
                    float z = (w.Pos[list[i]].z + w.Pos[list[i + 1]].z + w.Pos[list[i + 2]].z) / 3f;
                    if (z < rearEnd || z > frontEnd) Lay(i, 0, q => q);
                    else if (z < -half) Lay(i, 1, q => Map(q, rearEnd, -half, rearEnd, Third - half));
                    else if (z < half) { Lay(i, 2, q => q + Third); Lay(i, 3, q => q + Second); }
                    else Lay(i, 4, q => Map(q, half, frontEnd, Second + half, frontEnd));
                    if (z > plain0 && z < plain1) Lay(i, 5, q => Map(q, plain0, plain1, Third + half, Second - half)); // between the two
                }
            }

            for (int v = 0; v < n0; v++)
                if (place.TryGetValue(w.Island[v], out Func<Vector3, float> to)) { Vector3 p = w.Pos[v]; p.z = to(p); w.Pos[v] = p; }
            Loader.Log($"  {src.name}: {moved} frame pieces moved, {copied.Count} of them copied; {boxes.Count} axle box parts lowered; {laid.Count} bar vertices laid");
            return w.Build("_four");
        }

        /// Where a piece of the frame goes: its new z by position, or null to leave it. copy: it is the middle axle's, so the second gets one too.
        private static Func<Vector3, float> Piece(Bounds b, out bool copy)
        {
            copy = false;
            Vector3 lo = b.min, hi = b.max;
            float wide = Mathf.Max(Mathf.Abs(lo.x), Mathf.Abs(hi.x)), z = b.center.z, length = b.size.z;
            if (SandPipe(b)) return p => p.z + (p.z < 0.3f ? (Third + Sink) * Mathf.Clamp01((1.55f - p.y) / 0.4f) : 0f);
            if (z < -1.6f || z > 1.5f || length > 3f) return null;
            // Reverse shaft's lifting arms, between the frames: from the shaft forward to the links' hangers.
            if (wide < 0.45f)
                return lo.y > 1.0f && hi.y < 1.16f && lo.x * hi.x > 0f && lo.z > 0.78f && hi.z < 1.34f
                    ? p => p.z + Mathf.Lerp(Lift, Rocker, Mathf.InverseLerp(0.94f, 1.23f, p.z)) : (Func<Vector3, float>)null;
            if (wide >= 0.57f && wide <= 0.72f && hi.y < 1.52f)
            {
                if (Mathf.Abs(z) < 0.53f && length < 1.3f) { copy = true; return p => p.z + Third; }             // pedestal, box, spring, hangers
                if (z > 0.72f && z < 1.02f && lo.y > 1.0f) return p => p.z + Lift;                                 // reverse shaft's bearings
                if (z > 0.66f && z < 0.78f) return p => p.z + (Second + Third) / 2f - 0.715f;                      // cross tie, to between the two
                if (z > 1.08f && z < 1.46f && lo.y > 0.68f && hi.y < 1.08f) return p => p.z + Rocker;              // rocker bearings' bolts
                if (z > -1.32f && z < -1.18f && hi.y < 1.06f) return p => p.z + (Third + RearZ) / 2f + 1.25f;     // rear cross tie
                if (z > -1.18f && z < -0.60f) return length > 0.8f
                    ? p => Map(p.z, -1.54f, -0.43f, -1.54f, -1.07f)                                                // equalizer
                    : (Func<Vector3, float>)(p => p.z - 0.325f);                                                   // its fulcrum
                return null;
            }
            // Rocker bearings: the part that reaches out past the wheel backs is as narrow as the gap.
            if (wide > 0.78f && wide < 0.92f && z > 1.15f && z < 1.40f && lo.y > 0.65f && hi.y < 1.05f)
                return p => 1.272f + Rocker + (p.z - 1.272f) * Mathf.Lerp(1f, 0.35f, Mathf.InverseLerp(0.60f, 0.66f, Mathf.Abs(p.x)));
            return null;
        }

        /// An axle box or what turns in it, on any of the three stock axles. They go down half as far as the axle: further and
        /// they would cut the binder below, and the axle is within them still.
        private static bool AxleBox(Bounds b)
        {
            float wide = Mathf.Max(Mathf.Abs(b.min.x), Mathf.Abs(b.max.x)), z = b.center.z;
            return wide > 0.45f && wide < 0.72f && b.min.y > 0.38f && b.max.y < 0.95f && b.size.y > 0.15f && b.size.z < 0.5f &&
                   Mathf.Min(Mathf.Abs(z), Mathf.Min(Mathf.Abs(z - FrontZ), Mathf.Abs(z - RearZ))) < 0.05f;
        }

        /// The pipe to the back of the old middle driver, and the clip on it.
        private static bool SandPipe(Bounds b)
        {
            Vector3 lo = b.min, hi = b.max;
            float wide = Mathf.Max(Mathf.Abs(lo.x), Mathf.Abs(hi.x));
            if (wide < 0.72f || wide > 1.10f || lo.x * hi.x < 0f || lo.z > -0.5f || lo.z < -1f) return false;
            return lo.y < 0.20f && b.size.y > 1.2f || lo.y > 0.35f && hi.y < 0.50f && b.size.z < 0.1f;
        }
    }
}
