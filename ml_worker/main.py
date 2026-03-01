import os
import pika
import json
import time
import logging

from transformers import pipeline
from services.balance import deduct_balance
from models import User, Wallet, Transaction, Prediction, MLModel
from models.prediction import TaskStatus
from utils.constants import MODEL_PRICING, DEFAULT_COST
from sqlmodel import create_engine, Session, select
from uuid import uuid4


logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

logger.info("Loading Hugging Face sentiment model...")
sentiment_pipe = pipeline(
    "text-classification",
    model="tabularisai/multilingual-sentiment-analysis",
    device=-1  # CPU
)
logger.info("Model loaded successfully")

DB_HOST = os.getenv("DB_HOST", "database")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_USER = os.getenv("DB_USER", "ml_user")
DB_PASS = os.getenv("DB_PASS", "ml_password")
DB_NAME = os.getenv("DB_NAME", "ml_service")

DATABASE_URL = f"postgresql+psycopg://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
engine = create_engine(DATABASE_URL, echo=False)

def process_task(ch, method, properties, body):
    try:
        task = json.loads(body)
        task_id = task.get("task_id")
        logger.info(f"Received task_id: {task_id}")

        max_retries = 3
        for attempt in range(max_retries):
            with Session(engine) as session:
                prediction = session.exec(
                    select(Prediction).where(Prediction.task_id == task_id)
                ).first()
                if prediction:
                    model_output = sentiment_pipe(task["input_text"])
                    if not model_output:
                        raise ValueError("Model returned empty result")
                    result = model_output[0].get("label", "Neutral")
                    prediction.result = result
                    prediction.status = TaskStatus.COMPLETED
                    session.add(prediction)

                    model_id = task.get("model_id", "MSA")
                    expected_cost = MODEL_PRICING.get(model_id, DEFAULT_COST)
                    actual_cost = task.get("cost", expected_cost)
                    wallet = session.exec(select(Wallet).where(Wallet.user_id == task["user_id"])).first()
                    if not wallet or wallet.balance < actual_cost:
                        logger.warning(f"Insufficient balance for user {task['user_id']}")
                        return
                    deduct_balance(task["user_id"], actual_cost, session)
                    session.commit()
                    logger.info(f"Completed {task_id} → {result}")
                    return
                else:
                    logger.warning(f"Prediction not found for task_id: {task_id}, attempt {attempt + 1}/{max_retries}")
                    time.sleep(1)
        logger.error(f"Prediction not found after {max_retries} attempts for task_id: {task_id}")

    except Exception as e:
        logger.error(f"Error processing task: {e}", exc_info=True)
        try:
            task = json.loads(body)
            task_id = task.get("task_id")
            with Session(engine) as session:
                prediction = session.exec(
                    select(Prediction).where(Prediction.task_id == task_id)
                ).first()
                if prediction:
                    prediction.status = TaskStatus.FAILED
                    prediction.error = str(e)
                    session.add(prediction)
                    session.commit()
                    logger.info(f"Marked task {task_id} as FAILED")
        except Exception as db_error:
            logger.error(f"Failed to update task status to FAILED: {db_error}")
    finally:
        ch.basic_ack(delivery_tag=method.delivery_tag)

def main():
    rabbitmq_host = os.getenv("RABBITMQ_HOST", "rabbitmq")
    rabbitmq_user = os.getenv("RABBITMQ_DEFAULT_USER", "guest")
    rabbitmq_pass = os.getenv("RABBITMQ_DEFAULT_PASS", "guest")

    logger.info(f"Connecting to RabbitMQ at {rabbitmq_host} as user '{rabbitmq_user}'")

    credentials = pika.PlainCredentials(rabbitmq_user, rabbitmq_pass)
    connection_params = pika.ConnectionParameters(
        host=rabbitmq_host,
        port=5672,
        virtual_host="/",
        credentials=credentials,
        heartbeat=30,
        blocked_connection_timeout=2
    )
    connection = pika.BlockingConnection(connection_params)
    channel = connection.channel()
    # создание очереди, один воркер - одна задача
    channel.queue_declare(queue='ml_tasks', durable=True)
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(
        queue='ml_tasks',
        on_message_callback=process_task,
        auto_ack=False
    )
    logger.info("Waiting for messages")
    channel.start_consuming()

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.error(f"Worker crashed: {e}")
        raise