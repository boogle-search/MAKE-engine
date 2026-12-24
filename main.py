import math
import os
import pygame

pygame.init()
screen = pygame.display.set_mode((800, 600))
clock = pygame.time.Clock()

# [room_id, (x1, y1, x2, y2), offset, height_pct, color, floor_color, ceiling_color, is_solid]
walls = [
    # 1st Floor (Room 1 + Hallway 0)
    [1, (20, -20, 20, 20), 0, 100, (180, 180, 180), (90, 65, 40), (100, 120, 150), True],   
    [1, (20, 20, -20, 20), 0, 100, (140, 140, 140), (90, 65, 40), (100, 120, 150), True],   
    [1, (-20, -20, 20, -20), 0, 100, (140, 140, 140), (90, 65, 40), (100, 120, 150), True], 
    [1, (-20, 20, -20, 5), 0, 100, (180, 180, 180), (90, 65, 40), (100, 120, 150), True],   
    [1, (-20, 5, -20, -5), 0, 100, None, (90, 65, 40), (100, 120, 150), False],            
    [0, (-20, 5, -20, -5), 0, 100, None, (90, 65, 40), (100, 120, 150), False],            
    [0, (-20, 5, -35, 5), 0, 100, (140, 140, 140), (90, 65, 40), (100, 120, 150), True],   
    [0, (-20, -5, -35, -5), 0, 100, (140, 140, 140), (90, 65, 40), (100, 120, 150), True], 
    [0, (-35, 5, -35, -5), 0, 100, None, (90, 65, 40), (100, 120, 150), False],            
    [1, (-20, -5, -20, -20), 0, 25, (180, 180, 180), (90, 65, 40), (100, 120, 150), True],  # winbtm
    [1, (-20, -5, -20, -20), 75, 25, (180, 180, 180), (90, 65, 40), (100, 120, 150), True], # wintop
    [2, (-10, 5, -10, 0), 0, 10, (140, 140, 140), (140, 140, 140), None, True],            # stairwall1
    [2, (-15, 5, -15, 0), 0, 10, (140, 140, 140), (140, 140, 140), None, True],            # stairwall2
    [2, (-10, 5, -15, 5), 0, 10, (140, 140, 140), (140, 140, 140), None, True],            # stairwall3
    [2, (-10, 0, -15, 0), 0, 10, (140, 140, 140), (140, 140, 140), None, True],            # stairwall4
    [3, (-10, 10, -10, 5), 0, 20, (140, 140, 140), (140, 140, 140), (140, 140, 140), True], # stairwall1
    [3, (-15, 10, -15, 5), 0, 20, (140, 140, 140), (140, 140, 140), (140, 140, 140), True], # stairwall2
    [3, (-10, 10, -15, 10), 0, 20, (140, 140, 140), (140, 140, 140), (140, 140, 140), True],# stairwall3
    [3, (-10, 5, -15, 5), 0, 20, (140, 140, 140), (140, 140, 140), (140, 140, 140), True],  # stairwall4
]

# [id, (x1, y1, x2, y2), v, color]
ramps = [
    [1, (5, -2, 12, -2), (0, 0), (175, 185, 200)],
    [1, (12, -2, 12, 10), (0, 30), (175, 185, 200)],
    [1, (12, 10, 5, 10), (30, 30), (175, 185, 200)],
    [1, (5, 10, 5, -2), (30, 0), (175, 185, 200)],
]

# [x, y, z, image_file, height_pct, can_die]
entities = [
    [12.0, 0.0, 0.0, "monster.png", 75, False],  # Immortal
    [-28.0, 0.0, 0.0, "monster.png", 75, True],  # Killable
]

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sprite_cache = {}
def get_sprite(path):
    if path not in sprite_cache:
        full_path = path if os.path.isabs(path) else os.path.join(BASE_DIR, path)
        if os.path.exists(full_path):
            sprite_cache[path] = pygame.image.load(full_path).convert_alpha()
        else:
            sprite_cache[path] = None
    return sprite_cache[path]

gun_img = get_sprite("gun.png")
if gun_img is not None:
    bounds = gun_img.get_bounding_rect()
    if bounds.width > 0 and bounds.height > 0:
        gun_img = gun_img.subsurface(bounds).copy()
    gun_img = pygame.transform.scale(gun_img, (210, 210))

px, py, pz, vz, angle, look = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
PLAYER_HEIGHT = 32.0
FOV_SCALE = math.tan(math.radians(60) / 2)
bob_timer = 0.0
recoil = 0.0
col_zbuffer = [9999.0] * 160

def parse_v(v):
    if isinstance(v, (tuple, list)):
        return float(v[0]), float(v[1])
    return 0.0, float(v)

def ray_hit(ox, oy, dx, dy, x1, y1, x2, y2):
    wx, wy = x2 - x1, y2 - y1
    denom = dx * wy - dy * wx
    if abs(denom) < 1e-8:
        return None
    t = ((x1 - ox) * wy - (y1 - oy) * wx) / denom
    u = ((x1 - ox) * dy - (y1 - oy) * dx) / denom
    if t > 0 and 0.0 <= u <= 1.0:
        return t
    return None

def ray_hit_u(ox, oy, dx, dy, x1, y1, x2, y2):
    wx, wy = x2 - x1, y2 - y1
    denom = dx * wy - dy * wx
    if abs(denom) < 1e-8:
        return None
    t = ((x1 - ox) * wy - (y1 - oy) * wx) / denom
    u = ((x1 - ox) * dy - (y1 - oy) * dx) / denom
    if t > 0 and 0.0 <= u <= 1.0:
        return t, u
    return None

def point_to_seg_dist(px, py, x1, y1, x2, y2):
    wx, wy = x2 - x1, y2 - y1
    seg_len_sq = wx * wx + wy * wy
    if seg_len_sq == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * wx + (py - y1) * wy) / seg_len_sq))
    return math.hypot(px - (x1 + t * wx), py - (y1 + t * wy))

def point_in_poly(px, py, pts):
    inside = False
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        if ((y1 > py) != (y2 > py)) and (px < (x2 - x1) * (py - y1) / (y2 - y1 + 1e-12) + x1):
            inside = not inside
    return inside

def group_ramps():
    grouped = {}
    for r_id, (x1, y1, x2, y2), v, color in ramps:
        v1, v2 = parse_v(v)
        grouped.setdefault(r_id, []).append((x1, y1, x2, y2, v1, v2, color))
    return grouped

def get_ramp_surface_z(x, y):
    best_z = -9999.0
    for r_id, edges in group_ramps().items():
        if len(edges) < 3:
            continue
        poly_pts = [(e[0], e[1]) for e in edges]
        if point_in_poly(x, y, poly_pts):
            num, den = 0.0, 0.0
            for x1, y1, x2, y2, v1, v2, _ in edges:
                z1 = 50.0 * (v1 / 100.0)
                d = math.hypot(x - x1, y - y1)
                if d < 1e-4:
                    num, den = z1, 1.0
                    break
                w = 1.0 / (d * d)
                num += w * z1
                den += w
            if den > 0:
                best_z = max(best_z, num / den)
    return best_z

def collides_wall(nx, ny, feet_z):
    head_z = feet_z + PLAYER_HEIGHT
    for room_id, (x1, y1, x2, y2), offset, height_pct, color, floor_color, ceiling_color, is_solid in walls:
        if not is_solid:
            continue
        bot_z = 50.0 * (offset / 100.0)
        top_z = bot_z + 50.0 * (height_pct / 100.0)
        if head_z > bot_z + 1.0 and feet_z < top_z - 1.0:
            if point_to_seg_dist(nx, ny, x1, y1, x2, y2) < 1.2:
                return True

    slope_z = get_ramp_surface_z(nx, ny)
    if slope_z > feet_z + 4.5:
        return True
    return False

def get_vertical_limits(x, y, feet_z, room_bounds):
    floor_z = -9999.0
    ceil_z = 9999.0

    for r_id, (r_floor, r_ceil, f_col, c_col) in room_bounds.items():
        dists = []
        for wall_r_id, (x1, y1, x2, y2), *_ in walls:
            if wall_r_id == r_id:
                t = ray_hit(x, y, 1.0, 0.0001, x1, y1, x2, y2)
                if t is not None and not any(abs(d - t) < 0.1 for d in dists):
                    dists.append(t)

        if len(dists) % 2 == 1:
            if f_col is not None and feet_z >= r_floor - 2.0:
                floor_z = max(floor_z, r_floor)
            if c_col is not None and feet_z >= r_ceil - 2.0:
                floor_z = max(floor_z, r_ceil)
            if c_col is not None and feet_z + PLAYER_HEIGHT <= r_ceil + 2.0 and r_ceil >= feet_z + PLAYER_HEIGHT - 2.0:
                ceil_z = min(ceil_z, r_ceil)

    ramp_z = get_ramp_surface_z(x, y)
    if ramp_z > -9000.0 and feet_z >= ramp_z - 4.5:
        floor_z = max(floor_z, ramp_z)

    return floor_z, ceil_z

running = True
while running:
    dt = clock.tick(60) / 1000.0
    dx = math.cos(angle)
    dy = math.sin(angle)
    plane_x = -dy * FOV_SCALE
    plane_y = dx * FOV_SCALE

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_f:
            recoil = 28.0
            best_idx = None
            best_depth = col_zbuffer[80]
            inv_det = 1.0 / (plane_x * dy - dx * plane_y)
            for idx, (ex, ey, ez, img_path, height_pct, can_die) in enumerate(entities):
                rx, ry = ex - px, ey - py
                cam_x = inv_det * (dy * rx - dx * ry)
                depth = inv_det * (-plane_y * rx + plane_x * ry)
                if 0.2 < depth < best_depth and abs(cam_x / depth) < 0.18:
                    best_depth = depth
                    best_idx = idx
            if best_idx is not None and entities[best_idx][5]:
                entities.pop(best_idx)

    room_bounds = {}
    for r_id, _, off, h_pct, _, f_col, c_col, _ in walls:
        bz = 50.0 * (off / 100.0)
        tz = bz + 50.0 * (h_pct / 100.0)
        if r_id not in room_bounds:
            room_bounds[r_id] = [bz, tz, f_col, c_col]
        else:
            room_bounds[r_id][0] = min(room_bounds[r_id][0], bz)
            room_bounds[r_id][1] = max(room_bounds[r_id][1], tz)
            if room_bounds[r_id][2] is None:
                room_bounds[r_id][2] = f_col
            if room_bounds[r_id][3] is None:
                room_bounds[r_id][3] = c_col

    keys = pygame.key.get_pressed()
    if keys[pygame.K_LEFT]:
        angle -= 2.5 * dt
    if keys[pygame.K_RIGHT]:
        angle += 2.5 * dt
    if keys[pygame.K_UP]:
        look = min(0.4, look + 1.5 * dt)
    if keys[pygame.K_DOWN]:
        look = max(-0.4, look - 1.5 * dt)

    dx = math.cos(angle)
    dy = math.sin(angle)
    speed = 12.0 * dt
    nx, ny = px, py

    if keys[pygame.K_w]:
        nx += dx * speed
        ny += dy * speed
    if keys[pygame.K_s]:
        nx -= dx * speed
        ny -= dy * speed
    if keys[pygame.K_d]:
        nx += -dy * speed
        ny += dx * speed
    if keys[pygame.K_a]:
        nx -= -dy * speed
        ny -= dx * speed

    if not collides_wall(nx, py, pz + 3.0):
        px = nx
    if not collides_wall(px, ny, pz + 3.0):
        py = ny

    floor_z, ceil_z = get_vertical_limits(px, py, pz, room_bounds)
    on_ground = pz <= floor_z + 0.05

    if keys[pygame.K_SPACE] and on_ground:
        vz = 68.0

    vz -= 180.0 * dt
    pz += vz * dt

    if pz < floor_z:
        pz = floor_z
        vz = 0.0

    if pz + PLAYER_HEIGHT > ceil_z:
        pz = ceil_z - PLAYER_HEIGHT
        if vz > 0:
            vz = 0.0

    if pz < -250.0:
        px, py, pz, vz = 0.0, 0.0, 0.0, 0.0

    screen.fill((30, 30, 30))
    horizon = int(300 + look * 600)
    eye_z = pz + 25.0

    plane_x = -dy * FOV_SCALE
    plane_y = dx * FOV_SCALE
    grouped = group_ramps()

    col_zbuffer = [9999.0] * 160

    for col in range(160):
        cam_x = 2.0 * (col + 0.5) / 160.0 - 1.0
        rdx = dx + plane_x * cam_x
        rdy = dy + plane_y * cam_x

        hits = []
        for wall in walls:
            room_id, (x1, y1, x2, y2), offset, height_pct, color, floor_color, ceiling_color, is_solid = wall
            depth = ray_hit(px, py, rdx, rdy, x1, y1, x2, y2)
            if depth is not None:
                hits.append((max(0.1, depth), wall))

        hits.sort(key=lambda h: h[0])

        room_spans = {}
        draw_list = []

        for depth, wall in hits:
            room_id, (x1, y1, x2, y2), offset, height_pct, color, floor_color, ceiling_color, is_solid = wall
            bot_z = 50.0 * (offset / 100.0)
            top_z = bot_z + 50.0 * (height_pct / 100.0)

            top_y = int(horizon + (eye_z - top_z) * 120 / depth)
            bot_y = int(horizon + (eye_z - bot_z) * 120 / depth)

            if color is not None and bot_y > top_y:
                draw_list.append((depth, top_y, bot_y, color))
                if offset <= 0 and height_pct >= 100 and depth < col_zbuffer[col]:
                    col_zbuffer[col] = depth

            spans = room_spans.setdefault(room_id, [])
            if not any(abs(d - depth) < 0.1 for d in spans):
                spans.append(depth)

        for room_id, depths in room_spans.items():
            room_floor_z, room_ceil_z, floor_col, ceil_col = room_bounds[room_id]

            if len(depths) % 2 == 1 and room_floor_z <= eye_z <= room_ceil_z:
                far_depth = depths[-1]
                far_ceil_y = int(horizon + (eye_z - room_ceil_z) * 120 / far_depth)
                far_floor_y = int(horizon + (eye_z - room_floor_z) * 120 / far_depth)

                if ceil_col is not None and far_ceil_y > 0:
                    draw_list.append((far_depth + 0.01, 0, far_ceil_y, ceil_col))
                if floor_col is not None and far_floor_y < 600:
                    draw_list.append((far_depth + 0.01, far_floor_y, 600, floor_col))
            elif len(depths) >= 2:
                near_depth = depths[0]
                far_depth = depths[-1]

                far_ceil_y = int(horizon + (eye_z - room_ceil_z) * 120 / far_depth)
                near_ceil_y = int(horizon + (eye_z - room_ceil_z) * 120 / near_depth)
                if ceil_col is not None:
                    y1, y2 = min(near_ceil_y, far_ceil_y), max(near_ceil_y, far_ceil_y)
                    if y2 > y1:
                        z_order = near_depth - 0.01 if eye_z > room_ceil_z else far_depth + 0.01
                        draw_list.append((z_order, y1, y2, ceil_col))
                        if eye_z > room_ceil_z and room_ceil_z >= 49.0 and z_order < col_zbuffer[col]:
                            col_zbuffer[col] = z_order

                far_floor_y = int(horizon + (eye_z - room_floor_z) * 120 / far_depth)
                near_floor_y = int(horizon + (eye_z - room_floor_z) * 120 / near_depth)
                if floor_col is not None:
                    y1, y2 = min(near_floor_y, far_floor_y), max(near_floor_y, far_floor_y)
                    if y2 > y1:
                        z_order = near_depth - 0.01 if eye_z < room_floor_z else far_depth + 0.01
                        draw_list.append((z_order, y1, y2, floor_col))
                        if eye_z < room_floor_z and z_order < col_zbuffer[col]:
                            col_zbuffer[col] = z_order

        for r_id, edges in grouped.items():
            if len(edges) < 3:
                continue
            color = edges[0][6]
            side_col = (int(color[0] * 0.78), int(color[1] * 0.78), int(color[2] * 0.78))
            col_hits = []

            for x1, y1, x2, y2, v1, v2, _ in edges:
                res = ray_hit_u(px, py, rdx, rdy, x1, y1, x2, y2)
                if res is not None:
                    depth, u = res
                    depth = max(0.15, depth)
                    z1 = 50.0 * (v1 / 100.0)
                    z2 = 50.0 * (v2 / 100.0)
                    wz = z1 + u * (z2 - z1)
                    sy = int(horizon + (eye_z - wz) * 120.0 / depth)
                    base_sy = int(horizon + (eye_z - 0.0) * 120.0 / depth)
                    col_hits.append((depth, sy, base_sy))

            if col_hits:
                col_hits.sort(key=lambda h: h[0])
                near_depth, near_sy, near_base_sy = col_hits[0]
                far_depth, far_sy, far_base_sy = col_hits[-1]

                if near_base_sy > near_sy:
                    draw_list.append((near_depth, near_sy, near_base_sy, side_col))

                if len(col_hits) >= 2:
                    top_sy = min(near_sy, far_sy)
                    bot_sy = max(near_sy, far_sy)
                    if bot_sy > top_sy:
                        draw_list.append((near_depth - 0.01, top_sy, bot_sy, color))
                elif far_sy < 600:
                    draw_list.append((0.04, far_sy, 600, color))

        draw_list.sort(key=lambda item: item[0], reverse=True)
        for _, y1, y2, col_rgb in draw_list:
            pygame.draw.rect(screen, col_rgb, (col * 5, y1, 5, y2 - y1))

    visible_entities = []
    inv_det = 1.0 / (plane_x * dy - dx * plane_y)
    for ent in entities:
        ex, ey, ez, img_path, height_pct, can_die = ent
        rx = ex - px
        ry = ey - py
        cam_x = inv_det * (dy * rx - dx * ry)
        depth = inv_det * (-plane_y * rx + plane_x * ry)
        if depth > 0.2:
            visible_entities.append((depth, cam_x, ez, img_path, height_pct))

    visible_entities.sort(key=lambda e: e[0], reverse=True)

    for depth, cam_x, ez, img_path, height_pct in visible_entities:
        sprite = get_sprite(img_path)
        if sprite is None:
            continue

        ent_h_world = 50.0 * (height_pct / 100.0)
        bot_y = int(horizon + (eye_z - ez) * 120.0 / depth)
        top_y = int(horizon + (eye_z - (ez + ent_h_world)) * 120.0 / depth)
        sprite_h = max(1, bot_y - top_y)
        aspect = sprite.get_width() / max(1, sprite.get_height())
        sprite_w = max(1, int(sprite_h * aspect))

        center_x = int((cam_x / depth + 1.0) * 400.0)
        left_x = center_x - sprite_w // 2
        right_x = left_x + sprite_w

        if right_x < 0 or left_x >= 800:
            continue

        scaled_sprite = pygame.transform.scale(sprite, (sprite_w, sprite_h))
        start_col = max(0, left_x // 5)
        end_col = min(159, right_x // 5)

        for col in range(start_col, end_col + 1):
            if depth < col_zbuffer[col]:
                tex_x = (col * 5 + 2) - left_x
                if 0 <= tex_x < sprite_w:
                    slice_rect = pygame.Rect(tex_x, 0, min(5, sprite_w - tex_x), sprite_h)
                    screen.blit(scaled_sprite, (col * 5, top_y), slice_rect)

    moving = keys[pygame.K_w] or keys[pygame.K_s] or keys[pygame.K_a] or keys[pygame.K_d]
    if moving and on_ground:
        bob_timer += dt * 10.0
    else:
        bob_timer = 0.0

    recoil = max(0.0, recoil - 140.0 * dt)

    if gun_img is not None:
        bob_x = int(math.cos(bob_timer) * 12) if moving else 0
        bob_y = int(abs(math.sin(bob_timer)) * 10) if moving else 0
        gun_x = 400 - gun_img.get_width() // 2 + 45 + bob_x
        gun_y = 600 - gun_img.get_height() + 15 + bob_y + int(recoil)
        screen.blit(gun_img, (gun_x, gun_y))

    pygame.display.flip()

pygame.quit()
