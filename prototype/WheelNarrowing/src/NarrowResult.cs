using UnityEngine;

namespace WheelNarrowing
{
    internal sealed class NarrowResult
    {
        public Mesh Mesh;
        public float NewOuterFace;   // |x| of the moved wheel's outer face
        public float OutboardLimit;  // |x| where the outboard parts (counterweight, crank pin) begin
        public float RMax;           // wheel radius
        public float CrankRadius;    // crank disc radius (covers the crank pin)
        public Vector2 PaintUV, SteelUV;
        public int PaintSub, SteelSub;
    }
}
