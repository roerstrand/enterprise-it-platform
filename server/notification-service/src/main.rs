mod configuration_item_created_event;

use std::env;
use std::error::Error;

use lapin::{Connection, ConnectionProperties};

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let rabbitmq_url = env::var("RABBITMQ_URL")?;
    let _connection = Connection::connect(&rabbitmq_url, ConnectionProperties::default()).await?;

    println!("Connected to RabbitMQ");

    Ok(())
}