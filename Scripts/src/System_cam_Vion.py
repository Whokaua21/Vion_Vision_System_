
import cv2
from cv2_enumerate_cameras import enumerate_cameras
from ultralytics import YOLO

model = YOLO("yolo11n.pt")

class System_Camera:

    def __init__(self):
        self.cameras_detected = []
        self.cameras_opened = []

    # =====================================
    # 1. IDENTIFICAR CÂMERAS
    # =====================================

    def Verify_Cams(self):

        print("\nDetectando câmeras...\n")

        self.cameras_detected.clear()

        cameras = enumerate_cameras()

        for camera in cameras:

            self.cameras_detected.append({
                "name": camera.name,
                "index": camera.index,
                "backend": camera.backend
            })

        if not self.cameras_detected:
            print("Nenhuma câmera encontrada!")
            return []

        for i, camera in enumerate(self.cameras_detected):

            print(f"[{i}] {camera['name']}")
            print(f"Índice: {camera['index']}")
            print(f"Backend: {camera['backend']}")
            print("------------------------")

        print(f"\nTotal: {len(self.cameras_detected)} câmeras")

        return self.cameras_detected

    # =====================================
    # 2. SELECIONAR CÂMERAS
    # =====================================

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

    # =====================================
    # 3. ABRIR CÂMERAS SELECIONADAS
    # =====================================

    def Open_Cams(self, cameras_selecionadas):

        self.cameras_opened.clear()

        # Abrir somente as selecionadas
        for info in cameras_selecionadas:

            cap = cv2.VideoCapture(
                info["index"],
                info["backend"]
            )

            if cap.isOpened():

                self.cameras_opened.append({
                    "name": info["name"],
                    "cap": cap
                })

                print(f"Câmera aberta: {info['name']}")

            else:

                print(f"Erro ao abrir: {info['name']}")
                cap.release()

        if not self.cameras_opened:
            print("Nenhuma câmera conseguiu abrir!")
            return

        # Captura simultânea
        try:

            while self.cameras_opened:

                for camera in self.cameras_opened:

                    ret, frame = camera["cap"].read()

                    if not ret:
                        print(
                            f"Falha na captura: {camera['name']}"
                        )
                        continue
                    results = model(frame)
                    frame_detect = results[0].plot()
                    cv2.imshow(camera["name"], frame_detect)

                # Pressione Q para encerrar
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

        finally:

            self.Close_Cams()

    # =====================================
    # 4. FECHAR CÂMERAS
    # =====================================

    def Close_Cams(self):

        for camera in self.cameras_opened:

            camera["cap"].release()

        self.cameras_opened.clear()

        cv2.destroyAllWindows()

        print("Câmeras encerradas!")


# =====================================
# 5. EXECUÇÃO DO SISTEMA
# =====================================

if __name__ == "__main__":

    Cameras = System_Camera()

    # Detectar câmeras disponíveis
    Cameras.Verify_Cams()

    # Escolher quais câmeras deseja utilizar
    selecionadas = Cameras.Select_Cams([0,1])

    # Abrir somente as selecionadas
    Cameras.Open_Cams(selecionadas)
