
import cv2
import threading
import time
from datetime import datetime
from ultralytics import YOLO
from cv2_enumerate_cameras import enumerate_cameras
from Relatorio_Vion import Vaion_vision_Relatorio
import os
from pathlib import Path 

# ==================================================
# THREAD DE CAPTURA DE CADA CÂMERA
# ==================================================


class CameraThread(threading.Thread):

    def __init__(self, cap, name):
        super().__init__(daemon=True)

        self.cap = cap
        self.name = name

        self.frame = None
        self.lock = threading.Lock()
        self.running = True

        self.erros = 0

    def run(self):

        while self.running:

            ret, frame = self.cap.read()

            if not ret:
                self.erros += 1

                if self.erros % 10 == 0:
                    print(f"[{self.name}] Falhas: {self.erros}")

                time.sleep(0.05)
                continue

            self.erros = 0

            with self.lock:
                self.frame = frame

        self.cap.release()

    def get_frame(self):

        with self.lock:
            if self.frame is not None:
                return self.frame.copy()

        return None

    def stop(self):
        self.running = False


# ==================================================
# SISTEMA PRINCIPAL DE CÂMERAS
# ==================================================

class System_Camera:

    def __init__(self):

        self.cameras_detected = []
        self.cameras_opened = []

        # Carrega a YOLO apenas uma vez
        self.model = YOLO("Scripts/src/modelo_/best (2).pt")

    # ==============================================
    # DETECTAR CÂMERAS
    # ==============================================
    def Verify_Cams(self):

        print("\nDetectando câmeras...\n")

        self.cameras_detected.clear()

        cameras = enumerate_cameras()

        for camera in cameras:

            info = {
                "name": camera.name,
                "index": camera.index,
                "backend": camera.backend
            }

            self.cameras_detected.append(info)

        for i, camera in enumerate(self.cameras_detected):

            print(f"[{i}] {camera['name']}")
            print(f"Índice: {camera['index']}")
            print(f"Backend: {camera['backend']}")
            print("--------------------------")

        print(f"Total: {len(self.cameras_detected)} câmeras")

        return self.cameras_detected
    
    def Gerar_Relatorio(self, imagem_save):
        try:
            relatorio = Vaion_vision_Relatorio(imagem_save)
            relatorio.Relatorio_IA()
        except Exception as erro:
            print(f"Erro no Relatorio IA: {erro}")
    
    def Save_frame(self, frame,nome_camera):
        pasta = Path("Scripts") / "src" / "Frame_Detects"
        pasta.mkdir(parents=True, exist_ok=True)

        horario = datetime.now().strftime(
            "%Y-%m-%d_%H-%M-%S-%f"
        )

        nome = f"{nome_camera}_{horario}.jpg"
        caminho = pasta / nome

        sucesso = cv2.imwrite(str(caminho), frame)

        if sucesso:
            return str(caminho)

        return False

    # ==============================================
    # SELECIONAR CÂMERAS
    # ==============================================

    def Select_Cams(self, indices):

        cameras_selecionadas = []

        for indice in indices:

            if 0 <= indice < len(self.cameras_detected):

                cameras_selecionadas.append(
                    self.cameras_detected[indice]
                )

            else:
                print(f"Índice inválido: {indice}")

        return cameras_selecionadas

    # ==============================================
    # ABRIR CÂMERAS COM THREADING
    # ==============================================
   
    def Open_Cams(self, cameras_selecionadas):

        # Limitar o prototipo a duas cameras
        if len(cameras_selecionadas) > 2:
            print("O prototipo aceita no maximo 2 cameras.")
            return

        self.cameras_opened.clear()

        # ==========================================
        # ABRIR CAMERAS
        # ==========================================

        for info in cameras_selecionadas:

            cap = cv2.VideoCapture(info["index"])

            if not cap.isOpened():
                print(f"Erro ao abrir: {info['name']}")
                cap.release()
                continue

            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_FPS, 30)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

            camera = CameraThread(cap, info["name"])

            self.cameras_opened.append(camera)
            camera.start()

            print(f"Câmera iniciada: {info['name']}")

        if not self.cameras_opened:
            print("Nenhuma câmera foi aberta!")
            return

        # ==========================================
        # CONFIGURACOES
        # ==========================================

        tempo_necessario = 20.0
        intervalo_deteccao = 0.3

        deteccoes = {}
        frames_detectados = {}
        ultimo_processamento = {}

        for camera in self.cameras_opened:
            ultimo_processamento[camera.name] = 0

        # ==========================================
        # PROCESSAMENTO
        # ==========================================

        try:

            while self.cameras_opened:

                for camera in self.cameras_opened:

                    frame = camera.get_frame()

                    if frame is None:
                        continue

                    tempo_atual = time.monotonic()

                    # ==================================
                    # YOLO
                    # ==================================

                    if (
                        tempo_atual - ultimo_processamento[camera.name]
                        >= intervalo_deteccao
                    ):

                        results = self.model.predict(
                            source=frame,
                            imgsz=416,
                            conf=0.40,
                            verbose=False,
                            max_det=10,
                            device="cpu"
                        )

                        resultado = results[0]

                        objetos_detectados = set()

                        # ==================================
                        # IDENTIFICAR OBJETOS
                        # ==================================

                        for box in resultado.boxes:

                            classe_id = int(box.cls[0])
                            nome_classe = self.model.names[classe_id]

                            objetos_detectados.add(nome_classe)

                            chave = (camera.name, nome_classe)

                            if chave not in deteccoes:

                                deteccoes[chave] = {
                                    "inicio": tempo_atual,
                                    "acionado": False
                                }

                            tempo_detectado = (
                                tempo_atual -
                                deteccoes[chave]["inicio"]
                            )

                            if tempo_detectado >= tempo_necessario:

                                if not deteccoes[chave]["acionado"]:

                                    imagem_save = self.Save_frame(
                                        frame.copy(),
                                        camera.name
                                    )

                                    if imagem_save:
                                        threading.Thread(
                                            target=self.Gerar_Relatorio,
                                            args=(imagem_save,),
                                            daemon=True
                                        ).start()

                                        print(
                                            f"Ocorrência registrada: "
                                            f"{camera.name} - {nome_classe}"
                                        )
                                    else:
                                        print("Erro ao salvar imagem")

                                    deteccoes[chave]["acionado"] = True

                        # ==================================
                        # REMOVER OBJETOS DESAPARECIDOS
                        # ==================================

                        for chave in list(deteccoes.keys()):

                            if chave[0] == camera.name:

                                if chave[1] not in objetos_detectados:
                                    del deteccoes[chave]

                        # ==================================
                        # SALVAR FRAME COM DETECCOES
                        # ==================================

                        frames_detectados[camera.name] = resultado.plot()

                        ultimo_processamento[camera.name] = time.monotonic()

                    # ==================================
                    # EXIBIR CAMERA
                    # ==================================

                    frame_detectado = frames_detectados.get(
                        camera.name
                    )

                    if frame_detectado is None:
                        frame_detectado = frame

                    cv2.imshow(camera.name, frame_detectado)

                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

        except KeyboardInterrupt:

            print("Encerrando câmeras...")

        finally:

            self.Close_Cams()



    # ==============================================
    # FECHAR CÂMERAS
    # ==============================================

    def Close_Cams(self):

        print("\nFechando câmeras...")

        for camera in self.cameras_opened:

            camera.stop()

        for camera in self.cameras_opened:

            camera.join(timeout=2)

        self.cameras_opened.clear()

        cv2.destroyAllWindows()

        print("Todas as câmeras foram encerradas!")


# ==================================================
# EXECUÇÃO PRINCIPAL
# ==================================================

if __name__ == "__main__":

    Cameras = System_Camera()

    # Detectar câmeras
    Cameras.Verify_Cams()

    # Selecionar as câmeras desejadas
    # Exemplo: primeira e segunda câmeras detectadas
    selecionadas = Cameras.Select_Cams([1])

    # Abrir câmeras
    Cameras.Open_Cams(selecionadas)
