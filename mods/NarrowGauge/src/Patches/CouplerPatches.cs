using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;
using HarmonyLib;
using Model;
using RollingStock;
using UnityEngine;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// Link-and-pin couplers (CouplerStyles). The game's Coupler is its own object per car end, under the car
    /// body: the knuckle's meshes, its open/close animation, the click target and sounds. The air hoses are
    /// separate end gear and stay as they are. For a link-and-pin car we hide the knuckle's meshes and hang a
    /// drawhead on the same transform, which the game places at the coupler pivot (0.276 m in from the car's
    /// end) and turns toward the coupled car every time the car moves. Coupling, slack and the click work as
    /// before; only the look changes.
    ///
    /// A link joins coupled cars: between two link-and-pin cars the one with the lower id draws it, pin to
    /// pin; a link-and-pin car coupled to a knuckle car draws it from its pin into the knuckle's throat. The
    /// link tilts to bridge a difference in coupler height.
    /// </summary>
    internal static class LinkPinCouplers
    {
        // coupler-local frame: +z out of the car, origin at the pivot, which is Coupler.Inset (0.276 m) in
        // from the car's end (the knuckle face)
        private const float End = 0.276f;
        // close to the coupling point: link-and-pin cars ride with their buffer beams a hand apart
        private const float Mouth = End - 0.02f;     // face of the drawhead
        private const float PinZ = Mouth - 0.07f;    // the coupling pin through the drawhead
        private const float KnuckleThroat = End - 0.05f;
        private const float LinkWidth = 0.075f;      // over the bars' centres
        private const float LinkBar = 0.014f;        // bar radius

        internal sealed class Gear
        {
            internal Coupler Coupler;
            internal List<MeshRenderer> Knuckle = new List<MeshRenderer>();
            internal List<MeshRenderer> Own = new List<MeshRenderer>();
            internal Transform Link;
            internal Transform BarL, BarR, CapA, CapB;
            internal bool Visible = true;
        }

        private static readonly ConditionalWeakTable<Coupler, Gear> Gears = new ConditionalWeakTable<Coupler, Gear>();
        private static readonly Dictionary<string, Mesh> Meshes = new Dictionary<string, Mesh>();

        internal static Gear Of(Coupler c) => c != null && Gears.TryGetValue(c, out Gear g) ? g : null;

        internal static void Attach(Car car, Coupler coupler)
        {
            if (coupler == null || Of(coupler) != null) return;
            var gear = new Gear { Coupler = coupler };
            Material mat = null;
            foreach (MeshRenderer mr in coupler.GetComponentsInChildren<MeshRenderer>(true))
            {
                gear.Knuckle.Add(mr);
                if (mat == null) mat = mr.sharedMaterial;
                mr.enabled = false;
            }
            Transform root = coupler.transform;
            gear.Own.Add(Part(root, "LinkPin Drawhead", Drawhead(), mat));
            var link = new GameObject("LinkPin Link").transform;
            link.SetParent(root, false);
            gear.Link = link;
            MeshRenderer Piece(string name, Mesh mesh, out Transform t)
            {
                MeshRenderer mr = Part(link, name, mesh, mat);
                t = mr.transform;
                return mr;
            }
            gear.Own.Add(Piece("Bar L", Bar(), out gear.BarL));
            gear.Own.Add(Piece("Bar R", Bar(), out gear.BarR));
            gear.Own.Add(Piece("End A", Cap(), out gear.CapA));
            gear.Own.Add(Piece("End B", Cap(), out gear.CapB));
            link.gameObject.SetActive(false);
            Gears.Add(coupler, gear);
        }

        private static MeshRenderer Part(Transform parent, string name, Mesh mesh, Material mat)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.layer = parent.gameObject.layer;
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = mat;
            return mr;
        }

        internal static void SetVisible(Gear gear, bool visible)
        {
            gear.Visible = visible;
            foreach (MeshRenderer mr in gear.Knuckle)
                if (mr != null) mr.enabled = false;
            foreach (MeshRenderer mr in gear.Own)
                if (mr != null) mr.enabled = visible;
        }

        /// <summary>After the game placed the coupler at this end: lay the link, or put it away.</summary>
        internal static void Update(Car car, Car.LogicalEnd end)
        {
            Coupler mine = car[end].Coupler;
            Gear gear = Of(mine);
            Car other = car.set?.GetCouplerConnection(car, end);
            Coupler theirs = other?[end == Car.LogicalEnd.A ? Car.LogicalEnd.B : Car.LogicalEnd.A].Coupler;
            Gear otherGear = Of(theirs);
            if (gear == null)
            {
                // a knuckle car: a link-and-pin car coupled to it draws the link; nothing to do here
                return;
            }
            bool draw = other != null && theirs != null
                        && (otherGear == null || string.CompareOrdinal(car.id, other.id) < 0);
            if (!draw)
            {
                if (gear.Link.gameObject.activeSelf) gear.Link.gameObject.SetActive(false);
                return;
            }
            Transform t = mine.transform, u = theirs.transform;
            Vector3 a = t.TransformPoint(new Vector3(0, 0, PinZ));
            Vector3 b = u.TransformPoint(new Vector3(0, 0, otherGear != null ? PinZ : KnuckleThroat));
            Vector3 d = b - a;
            float len = d.magnitude;
            if (len < 1e-3f) return;
            if (!gear.Link.gameObject.activeSelf) gear.Link.gameObject.SetActive(true);
            // the link lies flat: its plane holds the line between the pins and the car's sideways axis
            Vector3 up = Vector3.Cross(d, t.right);
            if (up.sqrMagnitude < 1e-8f) up = t.up;
            gear.Link.SetPositionAndRotation(a, Quaternion.LookRotation(d, up));
            gear.BarL.localPosition = new Vector3(-LinkWidth / 2, 0, len / 2);
            gear.BarR.localPosition = new Vector3(LinkWidth / 2, 0, len / 2);
            gear.BarL.localScale = gear.BarR.localScale = new Vector3(1, 1, len);
            gear.CapA.localPosition = Vector3.zero;
            gear.CapA.localRotation = Quaternion.Euler(0, 180, 0);
            gear.CapB.localPosition = new Vector3(0, 0, len);
            gear.CapB.localRotation = Quaternion.identity;
            foreach (MeshRenderer mr in gear.Own)
                if (mr != null) mr.enabled = gear.Visible;
        }

        // --- meshes, built once and shared ---------------------------------------------------------

        private sealed class Builder
        {
            internal readonly List<Vector3> V = new List<Vector3>();
            internal readonly List<Vector3> N = new List<Vector3>();
            internal readonly List<int> T = new List<int>();

            internal void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d)
            {
                Vector3 n = Vector3.Cross(b - a, d - a).normalized;
                int i = V.Count;
                V.Add(a); V.Add(b); V.Add(c); V.Add(d);
                for (int k = 0; k < 4; k++) N.Add(n);
                T.Add(i); T.Add(i + 1); T.Add(i + 2);
                T.Add(i); T.Add(i + 2); T.Add(i + 3);
            }

            /// <summary>Box from min to max, faces outward (Unity: clockwise seen from outside).</summary>
            internal void Box(Vector3 lo, Vector3 hi)
            {
                Vector3 P(int x, int y, int z) => new Vector3(x == 0 ? lo.x : hi.x, y == 0 ? lo.y : hi.y, z == 0 ? lo.z : hi.z);
                Quad(P(0, 0, 0), P(0, 1, 0), P(1, 1, 0), P(1, 0, 0));   // -z
                Quad(P(1, 0, 1), P(1, 1, 1), P(0, 1, 1), P(0, 0, 1));   // +z
                Quad(P(0, 0, 1), P(0, 1, 1), P(0, 1, 0), P(0, 0, 0));   // -x
                Quad(P(1, 0, 0), P(1, 1, 0), P(1, 1, 1), P(1, 0, 1));   // +x
                Quad(P(0, 1, 0), P(0, 1, 1), P(1, 1, 1), P(1, 1, 0));   // +y
                Quad(P(0, 0, 1), P(0, 0, 0), P(1, 0, 0), P(1, 0, 1));   // -y
            }

            /// <summary>A tube along a path of points (rings of seg vertices), smooth.</summary>
            internal void Tube(IList<Vector3> path, IList<Vector3> sideA, IList<Vector3> sideB, float r, int seg)
            {
                int start = V.Count;
                for (int i = 0; i < path.Count; i++)
                    for (int k = 0; k < seg; k++)
                    {
                        float ang = 2 * Mathf.PI * k / seg;
                        Vector3 n = Mathf.Cos(ang) * sideA[i] + Mathf.Sin(ang) * sideB[i];
                        V.Add(path[i] + r * n);
                        N.Add(n);
                    }
                for (int i = 0; i + 1 < path.Count; i++)
                    for (int k = 0; k < seg; k++)
                    {
                        int a = start + i * seg + k, b = start + i * seg + (k + 1) % seg;
                        int c = start + (i + 1) * seg + (k + 1) % seg, d = start + (i + 1) * seg + k;
                        // outward faces need sideA x sideB along the path (see the callers)
                        T.Add(a); T.Add(c); T.Add(d);
                        T.Add(a); T.Add(b); T.Add(c);
                    }
            }

            internal Mesh Done(string name)
            {
                var m = new Mesh { name = name };
                m.SetVertices(V);
                m.SetNormals(N);
                m.SetTriangles(T, 0);
                m.RecalculateBounds();
                return m;
            }
        }

        private static Mesh Cached(string key, Func<Mesh> make)
        {
            if (!Meshes.TryGetValue(key, out Mesh m) || m == null) Meshes[key] = m = make();
            return m;
        }

        /// <summary>
        /// A cast drawhead: a body reaching back into the car, a bell-mouth flange round the opening the link
        /// goes into, and the coupling pin standing through the top.
        /// </summary>
        private static Mesh Drawhead() => Cached("drawhead", () =>
        {
            var b = new Builder();
            float back = 0.02f, recess = Mouth - 0.05f;
            b.Box(new Vector3(-0.09f, -0.07f, back), new Vector3(0.09f, 0.07f, recess));
            // flange round the mouth: top, bottom, sides, leaving a 0.10 x 0.05 opening
            float ow = 0.05f, oh = 0.025f, fw = 0.115f, fh = 0.09f;
            b.Box(new Vector3(-fw, oh, recess), new Vector3(fw, fh, Mouth));
            b.Box(new Vector3(-fw, -fh, recess), new Vector3(fw, -oh, Mouth));
            b.Box(new Vector3(-fw, -oh, recess), new Vector3(-ow, oh, Mouth));
            b.Box(new Vector3(ow, -oh, recess), new Vector3(fw, oh, Mouth));
            // back of the opening, dark in shadow
            b.Box(new Vector3(-ow, -oh, recess - 0.005f), new Vector3(ow, oh, recess));
            // the pin, standing through the drawhead, with a head on top
            var path = new[] { new Vector3(0, -0.11f, PinZ), new Vector3(0, 0.15f, PinZ) };
            var sa = new[] { Vector3.right, Vector3.right };
            var sb = new[] { Vector3.back, Vector3.back };      // right x back = up, the path's way
            b.Tube(path, sa, sb, 0.016f, 8);
            b.Box(new Vector3(-0.03f, 0.15f, PinZ - 0.03f), new Vector3(0.03f, 0.17f, PinZ + 0.03f));
            return b.Done("linkpin-drawhead");
        });

        /// <summary>A straight bar of the link, 1 m long along +z, centred; scaled to the link's length.</summary>
        private static Mesh Bar() => Cached("bar", () =>
        {
            var b = new Builder();
            b.Tube(new[] { new Vector3(0, 0, -0.5f), new Vector3(0, 0, 0.5f) },
                   new[] { Vector3.right, Vector3.right }, new[] { Vector3.up, Vector3.up }, LinkBar, 8);
            return b.Done("linkpin-bar");
        });

        /// <summary>One rounded end of the link: a half ring bulging toward +z, joining the two bars.</summary>
        private static Mesh Cap() => Cached("cap", () =>
        {
            var b = new Builder();
            const int n = 8;
            float r = LinkWidth / 2;
            var path = new List<Vector3>();
            var sa = new List<Vector3>();
            var sb = new List<Vector3>();
            for (int i = 0; i <= n; i++)
            {
                float ang = Mathf.PI * i / n;                 // from -x round through +z to +x
                var radial = new Vector3(-Mathf.Cos(ang), 0, Mathf.Sin(ang));
                path.Add(r * radial);
                sa.Add(radial);
                sb.Add(Vector3.down);                         // radial x down = the path's way round
            }
            b.Tube(path, sa, sb, LinkBar, 8);
            return b.Done("linkpin-cap");
        });
    }

    [HarmonyPatch(typeof(Car), "SetupCouplers")]
    internal static class LinkPinSetupCouplers
    {
        static void Postfix(Car __instance)
        {
            try
            {
                if (!CouplerStyles.IsLinkPin(__instance)) return;
                LinkPinCouplers.Attach(__instance, __instance.EndGearA?.Coupler);
                LinkPinCouplers.Attach(__instance, __instance.EndGearB?.Coupler);
            }
            catch (Exception ex)
            {
                Loader.LogError($"Link-and-pin couplers on {__instance?.id}: {ex}");
            }
        }
    }

    /// <summary>The game shows and hides all of a coupler's meshes with the car: keep the knuckle hidden.</summary>
    [HarmonyPatch(typeof(Coupler), nameof(Coupler.SetVisible))]
    internal static class LinkPinCouplerVisible
    {
        static void Postfix(Coupler __instance, bool visible)
        {
            LinkPinCouplers.Gear gear = LinkPinCouplers.Of(__instance);
            if (gear != null) LinkPinCouplers.SetVisible(gear, visible);
        }
    }

    [HarmonyPatch(typeof(Car), "PositionCoupler")]
    internal static class LinkPinPositionCoupler
    {
        private static bool _failed;

        static void Postfix(Car __instance, Car.LogicalEnd logicalEnd)
        {
            if (_failed) return;
            try
            {
                LinkPinCouplers.Update(__instance, logicalEnd);
            }
            catch (Exception ex)
            {
                _failed = true;          // once, not every frame
                Loader.LogError($"Link-and-pin link update failed; links stop updating: {ex}");
            }
        }
    }
}
