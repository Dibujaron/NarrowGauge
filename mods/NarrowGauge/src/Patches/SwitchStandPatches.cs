using HarmonyLib;
using Track;
using UnityEngine;

namespace NarrowGauge.Patches
{
    /// <summary>
    /// Switch stands. The stand prefab is modelled around the track centreline of standard gauge: its origin is
    /// the centreline (at rail-base height), the stand sits out on its local -x side, and its headblock ties run
    /// across both rails. On narrow gauge the near rail is closer in, so the stand stood as far out as on standard
    /// gauge, with a gap to the points (issue #11).
    ///
    /// Move the stand in by half the difference in gauge, so it stands as far from its rail as on standard gauge,
    /// and shorten its headblock ties by the whole difference, keeping their overhang past the far rail. The
    /// headblock ties also take the switch's tie width. The terrain pad under the stand follows standPosition.
    /// </summary>
    internal static class SwitchStandPlacement
    {
        /// <summary>How far in from its standard-gauge place a stand goes: half the difference in gauge.</summary>
        internal static float InsetFor(Gauge gauge) => (Gauge.Standard.Inside - gauge.Inside) / 2f;
    }

    /// <summary>Calculate runs in the switch's gauge scope (SwitchCalculateScope); postfixes run before its finalizer.</summary>
    [HarmonyPatch(typeof(SwitchGeometry), nameof(SwitchGeometry.Calculate))]
    internal static class SwitchStandPosition
    {
        static void Postfix(ref SwitchGeometry __result)
        {
            float inset = SwitchStandPlacement.InsetFor(GaugeScope.Current());
            if (Mathf.Abs(inset) < 0.001f) return;
            // The stand's local +x points from the stand towards the track, whichever way the stand is flipped.
            __result.standPosition += __result.standRotation * (Vector3.right * inset);
        }
    }

    [HarmonyPatch(typeof(TrackObjectBuilder), "CreateSwitchStand")]
    internal static class SwitchStandHeadblockTies
    {
        static void Postfix(SwitchStand __result)
        {
            if (__result == null || __result.tieRenderers == null) return;
            float inset = SwitchStandPlacement.InsetFor(GaugeScope.Current());
            float widthScale = GaugeScope.TieWidthScale();
            if (Mathf.Abs(inset) < 0.001f && Mathf.Abs(widthScale - 1f) < 0.001f) return;

            Transform stand = __result.transform;
            Vector3 across = stand.right;
            Vector3 up = stand.up;
            foreach (Renderer renderer in __result.tieRenderers)
            {
                MeshFilter filter = renderer != null ? renderer.GetComponent<MeshFilter>() : null;
                if (filter == null || filter.sharedMesh == null) continue;
                Transform t = renderer.transform;
                Bounds bounds = filter.sharedMesh.bounds;

                // Which of the mesh's axes runs across the track (length), which up (thickness), which along (width).
                int lengthAxis = -1, upAxis = -1;
                float half = 0f, bestUp = 0f;
                for (int i = 0; i < 3; i++)
                {
                    Vector3 axis = Vector3.zero;
                    axis[i] = bounds.extents[i];
                    Vector3 world = t.TransformVector(axis);
                    float a = Mathf.Abs(Vector3.Dot(world, across));
                    if (a > half) { half = a; lengthAxis = i; }
                    float u = world.sqrMagnitude > 1e-8f ? Mathf.Abs(Vector3.Dot(world.normalized, up)) : 0f;
                    if (u > bestUp) { bestUp = u; upAxis = i; }
                }
                if (lengthAxis < 0 || upAxis < 0 || upAxis == lengthAxis) continue;
                if (half - inset < 0.25f) continue; // not a tie across the track
                int widthAxis = 3 - lengthAxis - upAxis;

                Vector3 centreBefore = t.TransformPoint(bounds.center);
                Vector3 scale = t.localScale;
                scale[lengthAxis] *= (half - inset) / half;
                scale[widthAxis] *= widthScale;
                t.localScale = scale;
                Vector3 centreAfter = t.TransformPoint(bounds.center);
                // The tie moved in with the stand; its stand end stays there and its far end comes in by the
                // whole difference, so its centre goes back to where it was on the track.
                t.position += centreBefore - centreAfter - across * inset;
            }
        }
    }
}
