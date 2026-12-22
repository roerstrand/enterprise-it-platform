use serde::Deserialize;

#[derive(Deserialize)]
pub struct ConfigurationItemCreatedEvent {
    pub id: i64,
    pub name: String,
    pub ci_type: String,
    pub environment: String,
    pub owner_user_id: Option<i64>,
}

impl ConfigurationItemCreatedEvent {
    pub fn from_json(message: &[u8]) -> Result<Self, serde_json::Error> {
        serde_json::from_slice(message)
    }

    pub fn notification_text(&self) -> String {
        let text = format!(
            "New {} {} was added to {}",
            self.ci_type, self.name, self.environment
        );

        match self.owner_user_id {
            Some(_) => text,
            None => format!("{text} and has no owner"),
        }
    }
}


#[cfg(test)]
mod tests {
    use super::ConfigurationItemCreatedEvent;

    #[test]
    fn notification_text_with_owner_describes_item() {
        let event = ConfigurationItemCreatedEvent {
            id: 12,
            name: String::from("db-12"),
            ci_type: String::from("database"),
            environment: String::from("production"),
            owner_user_id: Some(1),
        };

        assert_eq!(
            event.notification_text(),
            "New database db-12 was added to production"
        );
    }

    #[test]
    fn notification_text_without_owner_says_owner_is_missing() {
        let event = ConfigurationItemCreatedEvent {
            id: 13,
            name: String::from("cache-01"),
            ci_type: String::from("cache"),
            environment: String::from("staging"),
            owner_user_id: None,
        };

        assert_eq!(
            event.notification_text(),
            "New cache cache-01 was added to staging and has no owner"
        );
    }

    #[test]
    fn from_json_with_owner_reads_all_fields() {
        let message = br#"{"id": 12, "name": "db-12", "ci_type": "database", "environment": "production", "owner_user_id": 1}"#;

        let event = ConfigurationItemCreatedEvent::from_json(message).unwrap();

        assert_eq!(event.id, 12);
        assert_eq!(event.name, "db-12");
        assert_eq!(event.ci_type, "database");
        assert_eq!(event.environment, "production");
        assert_eq!(event.owner_user_id, Some(1));
    }

    #[test]
    fn from_json_with_null_owner_reads_none() {
        let message = br#"{"id": 13, "name": "cache-01", "ci_type": "cache", "environment": "staging", "owner_user_id": null}"#;

        let event = ConfigurationItemCreatedEvent::from_json(message).unwrap();

        assert_eq!(event.owner_user_id, None);
    }

    #[test]
    fn from_json_with_missing_fields_returns_error() {
        let result = ConfigurationItemCreatedEvent::from_json(b"{}");

        assert!(result.is_err());
    }
}
