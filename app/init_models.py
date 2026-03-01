from sqlmodel import Session, select
from database.database import engine
from models.ml_model import MLModel

def init_models():
    with Session(engine) as session:
        statement = select(MLModel).where(MLModel.model_id == "MSA")
        model = session.exec(statement).first()
        if not model:
            model = MLModel(
                model_id="MSA",
                name="Multilingual Sentiment Analysis"",
                cost=1,
                max_text_len=1000
            )
            session.add(model)
            session.commit()
            print("Model MSA created")
        else:
            print("Model MSA already exists")

if __name__ == "__main__":
    init_models()