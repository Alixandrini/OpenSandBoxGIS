import cv2
import numpy as np
import pyrealsense2 as rs

# ==============================================================================
# CONFIGURAÇÕES
# ==============================================================================
CALIB_FILE = "calib_d415_pj208.npz"

# Posição X da janela do projetor no desktop estendido (ajuste conforme o seu SO)
PROJ_OFFSET_X = 1920

# Fator de subamostragem da D415 (1 = resolução cheia, 2 = 4x mais rápido, 4 = ultra rápido)
STRIDE = 2

# Faixa de distância válida (em metros) para evitar ruído do sensor
Z_MIN, Z_MAX = 0.25, 3.0

# Faixa de variação de distância exibida no mapa de calor (em metros)
# Ex.: DELTA_RANGE = 0.15 significa de -15 cm (mais perto) até +15 cm (mais longe)
DELTA_RANGE = 0.15

# Zona morta (em metros): variações menores que isso ficam em neutro/preto (reduz tremor)
DEADZONE = 0.008


def main():
    # 1. Carregar calibração
    calib = np.load(CALIB_FILE)
    K_proj = calib["K_proj"]
    dist_proj = calib["dist_proj"]
    rvec = calib["rvec"]
    tvec = calib["tvec"]
    # proj_w, proj_h = int(calib["proj_size"][0]), int(calib["proj_size"][1])
    if "proj_size" in calib.files:
        proj_w, proj_h = int(calib["proj_size"][0]), int(calib["proj_size"][1])
    else:
        proj_w, proj_h = 1280, 720
        print(f"[!] Chave 'proj_size' ausente. Chaves encontradas: {calib.files}")
        print(f"[!] Usando resolução padrão: {proj_w}x{proj_h}")
    print(f"[+] Calibração carregada: {CALIB_FILE} (Projetor: {proj_w}x{proj_h})")

    # 2. Inicializar RealSense D415 (alinhada ao RGB, pois a calibração foi feita nesse referencial)
    pipeline = rs.pipeline()
    config = rs.config()
    config.enable_stream(rs.stream.color, 1280, 720, rs.format.bgr8, 30)
    config.enable_stream(rs.stream.depth, 1280, 720, rs.format.z16, 30)

    profile = pipeline.start(config)
    align = rs.align(rs.stream.color)

    # Fator de escala de profundidade da D415 (normalmente 0.001 m)
    depth_sensor = profile.get_device().first_depth_sensor()
    depth_scale = depth_sensor.get_depth_scale()

    # Intrínsecos da câmera RGB (referencial da profundidade alinhada)
    color_stream = profile.get_stream(rs.stream.color)
    intr = color_stream.as_video_stream_profile().get_intrinsics()
    fx, fy, cx, cy = intr.fx, intr.fy, intr.ppx, intr.ppy

    # Pré-calcular grade de coordenadas normalizadas da imagem (vetorizado)
    w_img, h_img = intr.width, intr.height
    us = np.arange(0, w_img, STRIDE, dtype=np.float32)
    vs = np.arange(0, h_img, STRIDE, dtype=np.float32)
    uu, vv = np.meshgrid(us, vs)
    x_norm = (uu - cx) / fx
    y_norm = (vv - cy) / fy

    # Abrir janela em tela cheia no Havit PJ208
    cv2.namedWindow("Projetor", cv2.WINDOW_NORMAL)
    cv2.moveWindow("Projetor", PROJ_OFFSET_X, 0)
    cv2.setWindowProperty("Projetor", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

    # Estado de referência (superfície base para calcular delta Z)
    ref_depth = 1.5  # Valor inicial de referência (em metros)

    # Kernel para fechar pequenos buracos na projeção
    dilate_kernel = np.ones((3, 3), dtype=np.uint8)

    print("==========================================================")
    print("PROJEÇÃO EM TEMPO REAL - D415 -> HAVIT PJ208")
    print("  [R] Capturar / Atualizar superfície de referência (Z0)")
    print("  [A] Alternar modo: Variacao (Delta Z) / Profundidade Absoluta")
    print("  [Q] Sair")
    print("==========================================================")

    mode_delta = True

    try:
        while True:
            frames = pipeline.wait_for_frames()
            aligned_frames = align.process(frames)
            depth_frame = aligned_frames.get_depth_frame()
            if not depth_frame:
                continue

            # Obter matriz de profundidade em metros (subamostrada)
            depth_raw = np.asanyarray(depth_frame.get_data())[::STRIDE, ::STRIDE]
            z = depth_raw.astype(np.float32) * depth_scale

            # Máscara de pixels válidos
            valid = (z > Z_MIN) & (z < Z_MAX)

            # Se ainda não houver referência, captura automaticamente no primeiro frame válido
            if ref_depth is None:
                ref_depth = z.copy()
                print("[*] Superfície de referência inicial capturada automaticamente.")

            # Cálculo do valor escalar para colorir
            if mode_delta:
                # Variação instantânea: negativo = aproximou (ex.: elevação na areia)
                #                       positivo = afastou (ex.: escavação)
                valid &= (ref_depth > Z_MIN) & (ref_depth < Z_MAX)
                delta_z = z - ref_depth

                # Aplicar zona morta para evitar cintilação em áreas paradas
                delta_z[np.abs(delta_z) < DEADZONE] = 0.0

                # Normalizar de [-DELTA_RANGE, +DELTA_RANGE] para [0, 255]
                norm = np.clip((delta_z + DELTA_RANGE) / (2.0 * DELTA_RANGE), 0.0, 1.0)
                val_u8 = (norm * 255.0).astype(np.uint8)
                cmap = cv2.applyColorMap(val_u8, cv2.COLORMAP_TURBO)
            else:
                # Profundidade absoluta dentro da faixa [Z_MIN, Z_MAX]
                norm = np.clip((z - Z_MIN) / (Z_MAX - Z_MIN), 0.0, 1.0)
                val_u8 = ((1.0 - norm) * 255.0).astype(np.uint8)
                cmap = cv2.applyColorMap(val_u8, cv2.COLORMAP_TURBO)

            # Extrair apenas os pontos 3D válidos (vetorizado)
            z_v = z[valid]
            if z_v.size == 0:
                continue

            x_v = x_norm[valid] * z_v
            y_v = y_norm[valid] * z_v
            pts_3d = np.column_stack((x_v, y_v, z_v))
            colors_v = cmap[valid]  # (M, 3) em BGR

            # Projetar os pontos 3D da D415 para o plano 2D do Havit PJ208
            uv_proj, _ = cv2.projectPoints(pts_3d, rvec, tvec, K_proj, dist_proj)
            uv_proj = uv_proj.reshape(-1, 2)

            u_p = np.round(uv_proj[:, 0]).astype(np.int32)
            v_p = np.round(uv_proj[:, 1]).astype(np.int32)

            # Filtrar apenas os pontos que caem dentro da resolução do projetor
            in_bounds = (u_p >= 0) & (u_p < proj_w) & (v_p >= 0) & (v_p < proj_h)
            u_p = u_p[in_bounds]
            v_p = v_p[in_bounds]
            colors_v = colors_v[in_bounds]

            # Montar imagem final do projetor (fundo preto)
            proj_canvas = np.zeros((proj_h, proj_w, 3), dtype=np.uint8)
            proj_canvas[v_p, u_p] = colors_v

            # Fechar pequenos buracos e suavizar levemente a projeção
            proj_canvas = cv2.dilate(proj_canvas, dilate_kernel, iterations=1)

            # Exibir no projetor
            cv2.imshow("Projetor", proj_canvas)

            # Preview pequeno no monitor principal (opcional)
            preview = cv2.resize(proj_canvas, (640, 360))
            lbl = "MODO: DELTA Z (R = zerar ref)" if mode_delta else "MODO: PROFUNDIDADE ABS"
            cv2.putText(preview, lbl, (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.imshow("Preview Controle", preview)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("r"):
                ref_depth = z.copy()
                print("[+] Nova superfície de referência (Z0) capturada!")
            elif key == ord("a"):
                mode_delta = not mode_delta
                print(f"[*] Modo alterado para: {'Delta Z' if mode_delta else 'Profundidade Absoluta'}")
            elif key == ord("q"):
                break

    finally:
        pipeline.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()