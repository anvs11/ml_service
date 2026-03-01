import pika
import json
from database.config import get_settings
import logging

logger = logging.getLogger(__name__)
settings = get_settings()

connection_params = pika.ConnectionParameters(
    host=settings.RABBITMQ_HOST,
    port=5672,
    virtual_host='/',
    credentials=pika.PlainCredentials(
        username=settings.RABBITMQ_DEFAULT_USER,
        password=settings.RABBITMQ_DEFAULT_PASS
    ),
    heartbeat=30,
    blocked_connection_timeout=2
)

def send_task(task_data):
    """
    Отправка задачи в очередь ml_tasks
    """
    logger.info(f"Sending task to RabbitMQ: {task_data['task_id']}")
    try:
        connection = pika.BlockingConnection(connection_params)
        channel = connection.channel()

        queue_name = 'ml_tasks'
        channel.queue_declare(queue='ml_tasks', durable=True)
        logger.info("[RM] Queue 'ml_tasks' declared")

        body = json.dumps(task_data)
        channel.basic_publish(
            exchange='',
            routing_key=queue_name,
            body=body,
            properties=pika.BasicProperties(delivery_mode=2)  # persistent message
        )
        logger.info(f"[RM] Message sent to 'ml_tasks': {len(body)} bytes")
        connection.close()
    except Exception as e:
        logger.error(f"Failed to send task to RabbitMQ: {e}", exc_info=True)
        raise