package domain

import "time"

type ConversationStatus string

const (
	ConversationStatusActive   ConversationStatus = "active"
	ConversationStatusArchived ConversationStatus = "archived"
	ConversationStatusDeleted  ConversationStatus = "deleted"
)

// Conversation represents the high-level state of a chatbot conversation.
//
// The domain model intentionally contains no MongoDB-specific types.
type Conversation struct {
	// DeletionImageIDs survives message cleanup so image deletion can be retried.
	DeletionImageIDs []string           `json:"-"`
	ID               string             `json:"id"`
	UserID           string             `json:"user_id"`
	Title            string             `json:"title,omitempty"`
	CurrentTask      string             `json:"current_task,omitempty"`
	Status           ConversationStatus `json:"status"`
	CreatedAt        time.Time          `json:"created_at"`
	UpdatedAt        time.Time          `json:"updated_at"`
}
