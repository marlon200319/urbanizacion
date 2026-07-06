import numpy as np
import cv2

from modules.garita import services
from models import Acceso
from extensions import db


def _jpg(seed):
    rng = np.random.default_rng(seed)
    img = rng.integers(0, 255, (160, 160, 3)).astype("uint8")
    return cv2.imencode(".jpg", img)[1].tobytes()


def test_enrolar_requiere_consentimiento(app):
    with app.app_context():
        rid = app.config["SEED"]["residente_id"]
        assert services.enrolar_rostro(_jpg(1), rid, consentimiento=False) is not None
        assert services.enrolar_rostro(_jpg(1), rid, consentimiento=True) is None


def test_identifica_enrolado_y_desconocido(app):
    with app.app_context():
        rid = app.config["SEED"]["residente_id"]
        img = _jpg(1)
        services.enrolar_rostro(img, rid, consentimiento=True)
        r = services.procesar_rostros(img)
        assert r["ok"] is True
        r2 = services.procesar_rostros(_jpg(2))
        assert r2["ok"] is False
        assert r2.get("alerta") is True


def test_purga_evidencia(app):
    from datetime import datetime, timedelta
    with app.app_context():
        rid = app.config["SEED"]["residente_id"]
        services.enrolar_rostro(_jpg(1), rid, consentimiento=True)
        services.procesar_rostros(_jpg(1))
        Acceso.query.update({"fecha_hora": datetime.utcnow() - timedelta(days=400)})
        db.session.commit()
        assert services.purgar_evidencia(dias=30) >= 1
