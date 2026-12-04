import uuid
from sqlalchemy.orm import Session

from src.main import Entregador, SessionLocal

db: Session = SessionLocal()

# Dois entregadores: um perto da Praça Mauá e um longe (São Paulo)
entregadores = [
    Entregador(
        id=uuid.uuid4(),
        nome="Entregador Perto",
        latitude=-22.8964,
        longitude=-43.1800,  
        disponivel=True,
    ),
    Entregador(
        id=uuid.uuid4(),
        nome="Entregador Longe",
        latitude=-23.5614,
        longitude=-46.6559,  
        disponivel=True,
    ),
]

db.add_all(entregadores)
db.commit()
for e in entregadores:
    print(e.id, e.nome, e.latitude, e.longitude, e.disponivel)
db.close()