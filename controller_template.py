_last_gear = 0.0

def get_gear_ratio(x, v, slope, mu, track_info):
    global _last_gear

    # -------------------- Constants --------------------
    V_FLAT      = 5.6
    V_UP        = 4.3
    V_DOWN_MAX  = 7.2

    V_MIN_CLIMB = 1.7
    K_P = 0.24

    GEAR_MIN = 0.0
    GEAR_MAX = 5.0

    PREP_UPHILL_DIST  = 15.0
    PREP_LOW_MU_DIST  = 8.0
    FINISH_COAST_DIST = 22.0

    STEEP_UP   = 0.22
    MOD_UP     = 0.07
    STEEP_DOWN = -0.10

    # -------------------- Finish logic --------------------
    finish = track_info.get("finish_line", None)
    if finish:
        dist_left = finish - x
        if dist_left < FINISH_COAST_DIST and v > 2.4:
            _last_gear = 0.0
            return 0.0

    # -------------------- TIME SAFETY FLOOR (KEY ADDITION) --------------------
    # Minimum acceptable speed rises as distance decreases
    if finish:
        progress = x / finish
        v_floor = 2.2 + 1.5 * progress   # from ~2.2 → ~3.7 m/s
    else:
        v_floor = 2.2

    # -------------------- Base target speed --------------------
    if slope < STEEP_DOWN:
        if v >= V_DOWN_MAX:
            _last_gear = 0.0
            return 0.0
        target_v = V_DOWN_MAX

    else:
        if slope > STEEP_UP:
            target_v = V_UP
        elif slope > MOD_UP:
            target_v = 0.5 * (V_UP + V_FLAT)
        elif slope < -0.03:
            target_v = V_DOWN_MAX
        else:
            target_v = V_FLAT

    # -------------------- Lookahead --------------------
    next_seg = track_info.get("next_segment", None)
    if next_seg:
        ns, _, next_slope, next_mu = next_seg
        d_next = ns - x

        if next_slope > STEEP_UP and 0 < d_next < PREP_UPHILL_DIST:
            target_v = max(target_v, V_FLAT + 0.9)

        if next_mu < 0.35 and 0 < d_next < PREP_LOW_MU_DIST and slope <= 0:
            target_v = min(target_v, V_FLAT)

    # -------------------- Stall & time protection --------------------
    if slope > STEEP_UP and v < V_MIN_CLIMB:
        base_gear = 3.6
    else:
        # Enforce minimum speed if falling behind
        effective_target = max(target_v, v_floor)
        speed_error = effective_target - v

        if speed_error <= 0:
            _last_gear = 0.0
            return 0.0

        base_gear = K_P * speed_error

    # -------------------- Friction-aware scaling --------------------
    mu_eff = max(0.30, min(1.0, mu))
    grip_factor = mu_eff ** 1.12
    gear = base_gear * grip_factor

    # -------------------- Gentle low-speed handling --------------------
    if v < 0.6 and abs(slope) < 0.05:
        gear = min(gear, 1.3)

    # -------------------- Smoothness limiter --------------------
    MAX_DELTA = 0.75
    delta = gear - _last_gear
    if delta > MAX_DELTA:
        gear = _last_gear + MAX_DELTA
    elif delta < -MAX_DELTA:
        gear = _last_gear - MAX_DELTA

    gear = max(GEAR_MIN, min(GEAR_MAX, gear))
    _last_gear = gear
    return gear
