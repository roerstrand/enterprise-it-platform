mod configuration_item_created_event;
mod notification_repository;

use configuration_item_created_event::ConfigurationItemCreatedEvent;
use futures_util::StreamExt;
use std::env;
use std::error::Error;

use lapin::options::{
    BasicAckOptions, BasicConsumeOptions, BasicRejectOptions, ExchangeDeclareOptions,
    QueueBindOptions, QueueDeclareOptions,
};
use lapin::types::FieldTable;
use lapin::{Connection, ConnectionProperties, ExchangeKind};
use sqlx::postgres::PgPoolOptions;

const EXCHANGE: &str = "cmdb_events";
const ROUTING_KEY: &str = "ci.created";
const QUEUE: &str = "notification_service.ci_created";

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let database_url = env::var("DATABASE_URL")?;
    let database_pool = PgPoolOptions::new().connect(&database_url).await?;
    sqlx::migrate!().run(&database_pool).await?;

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

        match ConfigurationItemCreatedEvent::from_json(&delivery.data) {
            Ok(event) => {
                println!("{}", event.notification_text());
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
