import cv2
import numpy as np
import pyrealsense2 as rs

# ==============================================================================
# CONFIGURAÇÕES DO PROJETOR E DO PADRÃO
# ==============================================================================
# Resolução nativa do sinal enviado ao Havit PJ208 (ajuste conforme o SO)
PROJ_W, PROJ_H = 1280, 720

# Posição X da janela do projetor no desktop estendido (ex.: 1920 se o monitor
# principal for Full HD e o projetor estiver à direita dele)
PROJ_OFFSET_X = 1920

# Grade de círculos assimétricos (colunas, linhas)
PATTERN_SIZE = (4, 11)  # 44 pontos

# Margens do padrão projetado (em pixels) para evitar distorção extrema nas bordas
MARGIN_X = 220
MARGIN_Y = 120
CIRCLE_RADIUS = 16


def generate_asymmetric_circles_pattern(width, height, pattern_size, margin_x, margin_y, radius):
    """Gera a imagem do padrão e as coordenadas 2D exatas (u, v) no projetor."""
    cols, rows = pattern_size
    img = np.full((height, width, 3), 255, dtype=np.uint8)  # Fundo branco

    usable_w = width - 2 * margin_x
    usable_h = height - 2 * margin_y

    # No padrão assimétrico do OpenCV, linhas ímpares deslocam meia coluna
    step_x = usable_w / (cols - 0.5)
    step_y = usable_h / (rows - 1)

    proj_pts = []
    for r in range(rows):
        for c in range(cols):
            u = margin_x + (c + (0.5 if r % 2 == 1 else 0.0)) * step_x
            v = margin_y + r * step_y
            proj_pts.append([u, v])
            cv2.circle(img, (int(round(u)), int(round(v))), radius, (0, 0, 0), -1, cv2.LINE_AA)

    return img, np.array(proj_pts, dtype=np.float32)


def get_robust_depth(depth_frame, u, v, half_win=2):
    """Obtém a profundidade mediana em uma janela (2*half_win+1)^2 para reduzir ruído."""
    w = depth_frame.get_width()
    h = depth_frame.get_height()
    u_i, v_i = int(round(u)), int(round(v))

    depths = []
    for dy in range(-half_win, half_win + 1):
        for dx in range(-half_win, half_win + 1):
            px = min(max(u_i + dx, 0), w - 1)
            py = min(max(v_i + dy, 0), h - 1)
            d = depth_frame.get_distance(px, py)
            if 0.15 < d < 5.0:  # Filtra zeros e pontos muito distantes
                depths.append(d)

    if len(depths) == 0:
        return None
    return float(np.median(depths))


def main():
    # 1. Gerar padrão do projetor
    proj_img, proj_2d_pts = generate_asymmetric_circles_pattern(
        PROJ_W, PROJ_H, PATTERN_SIZE, MARGIN_X, MARGIN_Y, CIRCLE_RADIUS
    )

    # Abrir janela em tela cheia no projetor
    cv2.namedWindow("Projetor", cv2.WINDOW_NORMAL)
    cv2.moveWindow("Projetor", PROJ_OFFSET_X, 0)
    cv2.setWindowProperty("Projetor", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
    cv2.imshow("Projetor", proj_img)

    # 2. Inicializar RealSense D415
    pipeline = rs.pipeline()
    config = rs.config()
    config.enable_stream(rs.stream.color, 1280, 720, rs.format.bgr8, 30)
    config.enable_stream(rs.stream.depth, 1280, 720, rs.format.z16, 30)

    profile = pipeline.start(config)
    align = rs.align(rs.stream.color)

    # Obter intrínsecos da câmera RGB (já que alinhamos depth -> color)
    color_stream = profile.get_stream(rs.stream.color)
    intrinsics = color_stream.as_video_stream_profile().get_intrinsics()

    # Estruturas para acumular as capturas
    all_obj_pts_3d = []   # Coordenadas 3D no sistema da D415 (lista de arrays Nx3)
    all_img_pts_2d = []   # Coordenadas 2D no projetor (lista de arrays Nx2)

    print("==========================================================")
    print("CALIBRAÇÃO REALSENSE D415 + HAVIT PJ208")
    print("Posicione uma placa branca plana na frente dos sensores.")
    print("  [ESPAÇO] Captura a pose atual (recomendado: 12 a 20 poses)")
    print("  [C]      Executa a calibração e salva 'calib_d415_pj208.npz'")
    print("  [Q]      Sair sem salvar")
    print("==========================================================")

    try:
        while True:
            frames = pipeline.wait_for_frames()
            aligned_frames = align.process(frames)

            depth_frame = aligned_frames.get_depth_frame()
            color_frame = aligned_frames.get_color_frame()
            if not depth_frame or not color_frame:
                continue

            color_img = np.asanyarray(color_frame.get_data())
            gray = cv2.cvtColor(color_img, cv2.COLOR_BGR2GRAY)

            # Detectar grid assimétrico de círculos
            found, centers = cv2.findCirclesGrid(
                gray,
                PATTERN_SIZE,
                flags=cv2.CALIB_CB_ASYMMETRIC_GRID + cv2.CALIB_CB_CLUSTERING,
            )

            vis = color_img.copy()
            if found:
                cv2.drawChessboardCorners(vis, PATTERN_SIZE, centers, found)
                status_text = f"Padrao OK | Poses salvas: {len(all_obj_pts_3d)} | [ESPACO] capturar"
                color_txt = (0, 255, 0)
            else:
                status_text = f"Padrao nao detectado | Poses salvas: {len(all_obj_pts_3d)}"
                color_txt = (0, 0, 255)

            cv2.putText(vis, status_text, (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color_txt, 2)
            cv2.imshow("RealSense D415 (Preview)", vis)

            key = cv2.waitKey(1) & 0xFF

            # Capturar pose
            if key == ord(" ") and found:
                pts_3d = []
                pts_2d = []
                valid = True

                for idx, pt in enumerate(centers.reshape(-1, 2)):
                    u_cam, v_cam = float(pt[0]), float(pt[1])
                    d = get_robust_depth(depth_frame, u_cam, v_cam, half_win=2)
                    if d is None:
                        valid = False
                        break
                    # Desprojeção para o referencial 3D da D415 (em metros)
                    p3d = rs.rs2_deproject_pixel_to_point(intrinsics, [u_cam, v_cam], d)
                    pts_3d.append(p3d)
                    pts_2d.append(proj_2d_pts[idx])

                if valid and len(pts_3d) == PATTERN_SIZE[0] * PATTERN_SIZE[1]:
                    all_obj_pts_3d.append(np.array(pts_3d, dtype=np.float32))
                    all_img_pts_2d.append(np.array(pts_2d, dtype=np.float32))
                    print(f"[+] Pose {len(all_obj_pts_3d)} capturada com sucesso!")
                else:
                    print("[!] Falha na leitura de profundidade de algum círculo. Tente novamente.")

            # Calibrar
            elif key == ord("c"):
                if len(all_obj_pts_3d) < 8:
                    print("[!] Capture pelo menos 8 poses (ideal: 12-20) antes de calibrar.")
                    continue

                print("\n[*] Calculando parâmetros intrínsecos e extrínsecos...")

                # Chute inicial para a matriz K do projetor (throw ratio típico ~1.35)
                fx_init = PROJ_W * 1.35
                K_init = np.array([
                    [fx_init, 0.0, PROJ_W / 2.0],
                    [0.0, fx_init, PROJ_H / 2.0],
                    [0.0, 0.0, 1.0],
                ], dtype=np.float64)
                dist_init = np.zeros((5, 1), dtype=np.float64)

                # Empilha todos os pontos 3D (já no sistema da D415) e 2D (projetor)
                # em uma única nuvem 3D global para estimar K, D, R e T diretamente
                # no referencial fixo da D415!
                pts_3d_global = np.vstack(all_obj_pts_3d)
                pts_2d_global = np.vstack(all_img_pts_2d)

                # Como todos os pontos já estão no sistema da D415, passamos como
                # uma única "vista" 3D não-planar para calibrateCamera:
                # (requer CALIB_USE_INTRINSIC_GUESS no OpenCV)
                rms, K_proj, dist_proj, rvecs, tvecs = cv2.calibrateCamera(
                    [pts_3d_global],
                    [pts_2d_global],
                    (PROJ_W, PROJ_H),
                    K_init,
                    dist_init,
                    flags=cv2.CALIB_USE_INTRINSIC_GUESS,
                )

                # Como os pontos já estavam em coords da D415, rvecs[0] e tvecs[0]
                # são exatamente a transformação extrínseca (R, T): D415 -> Projetor
                R_d415_to_proj, _ = cv2.Rodrigues(rvecs[0])
                T_d415_to_proj = tvecs[0]

                print(f"\n=== RESULTADO DA CALIBRAÇÃO ===")
                print(f"Erro RMS de reprojeção: {rms:.4f} pixels")
                print(f"\nMatriz Intrínseca K_proj:\n{K_proj}")
                print(f"\nDistorção dist_proj:\n{dist_proj.ravel()}")
                print(f"\nMatriz de Rotação R (D415 -> Projetor):\n{R_d415_to_proj}")
                print(f"\nVetor de Translação T (metros, D415 -> Projetor):\n{T_d415_to_proj.ravel()}")

                np.savez(
                    "calib_d415_pj208.npz",
                    K_proj=K_proj,
                    dist_proj=dist_proj,
                    R=R_d415_to_proj,
                    T=T_d415_to_proj,
                    rvec=rvecs[0],
                    tvec=tvecs[0],
                    rms=rms,
                )
                print("\n[+] Arquivo salvo com sucesso: calib_d415_pj208.npz")
                break

            elif key == ord("q"):
                break

    finally:
        pipeline.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()