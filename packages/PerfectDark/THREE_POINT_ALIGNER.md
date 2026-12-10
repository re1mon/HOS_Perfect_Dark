# HOS Three-Point Aligner

HOS Three-Point Aligner is a Houdini 22 shelf tool for orienting a mesh from
an ordered three-point frame.

1. Start at Object level and select the mesh to move.
2. Hold Shift and select three points on that mesh in order:
   - `0`: initial/contact point
   - `1`: forward point
   - `2`: plane-defining point
3. Press Enter.
4. Choose either Ground or Destination Object.

Ground mode places the selected frame at the world origin, levels its plane to
world Y, and maps the selected forward direction to world +Z.

Object mode asks for a destination geometry object, then an ordered Shift
selection of three destination points. The resulting alignment and adjustment
nodes are created inside the selected source geometry object:

```text
/obj/<source_object>/HOS_3Point_alignment
/obj/<source_object>/adjustment
```

The `adjustment` Transform SOP remains available for final offsets and
rotation tweaks. The original source SOP is left in the network as the input
to the alignment chain.
