import asyncio
import os

from aiokafka import AIOKafkaConsumer

from app.jobs import TOPIC, process


async def main():
    consumer = AIOKafkaConsumer(
        TOPIC, bootstrap_servers=os.getenv("KAFKA_URL", "localhost:9092"),
        group_id="globino-workers", auto_offset_reset="earliest",
        enable_auto_commit=False)
    await consumer.start()
    print("Worker ready")
    try:
        async for msg in consumer:
            job_id = msg.value.decode()
            await asyncio.to_thread(process, job_id)
            await consumer.commit()
            print("done", job_id)
    finally:
        await consumer.stop()


asyncio.run(main())
