pub struct ConfigurationItemCreatedEvent {
    pub id: i64,
    pub name: String,
    pub ci_type: String,
    pub environment: String,
    pub owner_user_id: Option<i64>,
}

impl ConfigurationItemCreatedEvent {
    pub fn notification_text(&self) -> String {
        let text = format!(
            "New {} {} was added to {}",
            self.ci_type, self.name, self.environment
        );

        match self.owner_user_id {
            Some(_) => text,
            None => format!("{text} and has no owner")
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
}