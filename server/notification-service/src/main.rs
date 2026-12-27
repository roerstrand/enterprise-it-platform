mod configuration_item_created_event;
mod notification_queues;
mod notification_repository;

use configuration_item_created_event::ConfigurationItemCreatedEvent;
use futures_util::StreamExt;
use lapin::message::Delivery;
use lapin::options::{
    BasicAckOptions, BasicConsumeOptions, BasicRejectOptions, ExchangeDeclareOptions,
    QueueBindOptions, QueueDeclareOptions,
};
use lapin::types::FieldTable;
use lapin::{Connection, ConnectionProperties, ExchangeKind};
use notification_repository::NotificationRepository;
use sqlx::postgres::PgPoolOptions;
use sqlx::types::Uuid;
use std::env;
use std::error::Error;

const EXCHANGE: &str = "cmdb_events";
const ROUTING_KEY: &str = "ci.created";
const QUEUE: &str = "notification_service.ci_created";

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let database_url = env::var("DATABASE_URL")?;
    let database_pool = PgPoolOptions::new().connect(&database_url).await?;
    sqlx::migrate!().run(&database_pool).await?;
    let notification_repository = NotificationRepository::new(database_pool);
    println!("Database is ready");

    let rabbitmq_url = env::var("RABBITMQ_URL")?;
    let connection = Connection::connect(&rabbitmq_url, ConnectionProperties::default()).await?;

    println!("Connected to RabbitMQ");

    let channel = connection.create_channel().await?;

    channel
        .exchange_declare(
            EXCHANGE.into(),
            ExchangeKind::Topic,
            ExchangeDeclareOptions {
                durable: true,
                ..Default::default()
            },
            FieldTable::default(),
        )
        .await?;

    channel
        .queue_declare(
            QUEUE.into(),
            QueueDeclareOptions {
                durable: true,
                ..Default::default()
            },
            FieldTable::default(),
        )
        .await?;

    channel
        .queue_bind(
            QUEUE.into(),
            EXCHANGE.into(),
            ROUTING_KEY.into(),
            QueueBindOptions::default(),
            FieldTable::default(),
        )
        .await?;

    println!("Queue {QUEUE} is ready");

    let mut consumer = channel
        .basic_consume(
            QUEUE.into(),
            "notification-service".into(),
            BasicConsumeOptions::default(),
            FieldTable::default(),
        )
        .await?;

    while let Some(delivery) = consumer.next().await {
        let delivery = delivery?;
        let Some(event_id) = read_event_id(&delivery) else {
            eprintln!("Rejected message without a valid event ID");
            delivery
                .reject(BasicRejectOptions { requeue: false })
                .await?;
            continue;
        };
        match ConfigurationItemCreatedEvent::from_json(&delivery.data) {
            Ok(event) => {
                let text = event.notification_text();

                if notification_repository.save(event_id, &text).await? {
                    println!("Saved: {text}");
                } else {
                    println!("Skipped duplicate: {text}");
                }
                delivery.ack(BasicAckOptions::default()).await?;
            }
            Err(error) => {
                eprintln!("Rejected unreadable message: {error}");
                delivery
                    .reject(BasicRejectOptions { requeue: false })
                    .await?;
            }
        }
    }

    Ok(())
}

fn read_event_id(delivery: &Delivery) -> Option<Uuid> {
    let message_id = delivery.properties.message_id().as_ref()?;
    Uuid::parse_str(message_id.as_str()).ok()
}
