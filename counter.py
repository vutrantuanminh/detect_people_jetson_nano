# counter.py — Virtual Line Crossing Counter (IN/OUT)
#
# Supports BOTH horizontal line (axis='y') and vertical line (axis='x').
# For side-mounted cameras where people walk left/right: use axis='x'.
# For overhead cameras where people walk top/bottom: use axis='y'.


class PeopleCounter:
    """
    Count people crossing a virtual line.

    axis='x' → VERTICAL line at line_x (person walks left↔right)
    axis='y' → HORIZONTAL line at line_y (person walks up↔down)
    """

    def __init__(self, line_pos, axis='x', min_crossing_distance=5, invert=False):
        """
        Args:
            line_pos             : Pixel position of the line (X if axis='x', Y if axis='y')
            axis                 : 'x' for vertical line, 'y' for horizontal line
            min_crossing_distance: Minimum travel to register crossing (avoids jitter)
            invert               : If True, swap IN/OUT directions
        """
        self.line_pos = line_pos
        self.axis     = axis.lower()
        self.min_dist = min_crossing_distance
        self.invert   = invert

        self.total_in  = 0
        self.total_out = 0

        # {object_id: (side, last_coord)}
        # side: 'left'/'right' for axis='x', 'above'/'below' for axis='y'
        self._state = {}

    # Keep backward-compatible properties
    @property
    def line_y(self):
        return self.line_pos if self.axis == 'y' else None

    @property
    def line_x(self):
        return self.line_pos if self.axis == 'x' else None

    @property
    def current_inside(self):
        return max(0, self.total_in - self.total_out)

    def _coord(self, centroid):
        """Return the relevant coordinate based on axis."""
        cx, cy = centroid
        return cx if self.axis == 'x' else cy

    def _side(self, coord):
        """Return which side of the line this coordinate is on."""
        if self.axis == 'x':
            return 'right' if coord >= self.line_pos else 'left'
        else:
            return 'below' if coord >= self.line_pos else 'above'

    def update(self, objects):
        """
        Update counter with current tracked objects.

        Args:
            objects: dict {object_id: (cx, cy)}

        Returns:
            (total_in, total_out, events)
        """
        events = []

        for obj_id, centroid in objects.items():
            coord        = self._coord(centroid)
            current_side = self._side(coord)

            if obj_id in self._state:
                prev_side, prev_coord = self._state[obj_id]
                dist = abs(coord - prev_coord)

                # Debug disabled to avoid I/O bottleneck on SD card
                # print(f"[DBG] ID={obj_id} {self.axis.upper()}={coord} "
                #       f"line={self.line_pos} side={current_side} "
                #       f"prev={prev_side} dist={dist:.0f}")

                if current_side != prev_side and dist >= self.min_dist:
                    # Default for axis='x': left→right = IN, right→left = OUT
                    # Default for axis='y': above→below = IN, below→above = OUT
                    if self.axis == 'x':
                        went_in = (prev_side == 'left' and current_side == 'right')
                    else:
                        went_in = (prev_side == 'above' and current_side == 'below')

                    if self.invert:
                        went_in = not went_in

                    if went_in:
                        self.total_in += 1
                        events.append({'id': obj_id, 'direction': 'IN'})
                        # print(f"[Counter] *** IN *** ID={obj_id} "
                        #       f"({prev_side}→{current_side}) dist={dist:.0f}")
                    else:
                        self.total_out += 1
                        events.append({'id': obj_id, 'direction': 'OUT'})
                        # print(f"[Counter] *** OUT *** ID={obj_id} "
                        #       f"({prev_side}→{current_side}) dist={dist:.0f}")
            else:
                # First time seeing this ID
                pass

            self._state[obj_id] = (current_side, coord)

        # NOTE: We intentionally do NOT delete states when an object leaves the
        # tracked set. This preserves which side they were on, so if the detector
        # misses them for 1-2 frames and they reappear on the other side, we still
        # know they crossed the line. At a door, we accumulate ~10-50 entries max.

        return self.total_in, self.total_out, events

    def reset(self):
        self.total_in  = 0
        self.total_out = 0
        self._state.clear()
