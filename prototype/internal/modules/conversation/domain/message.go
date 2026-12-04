package domain

import "time"

type MessageRole string

const (
	MessageRoleSystem    MessageRole = "system"
	MessageRoleUser      MessageRole = "user"
	MessageRoleAssistant MessageRole = "assistant"
)

// Message is a single conversational event.
//
// ImageID is deliberately a reference rather than raw image data. Image
// storage can later be handled independently from conversational memory.
type Message struct {
	TurnID         string      `json:"turn_id,omitempty"`
	ID             string      `json:"id"`
	ConversationID string      `json:"conversation_id"`
	Role           MessageRole `json:"role"`
	Text           string      `json:"text"`
	ImageID        string      `json:"image_id,omitempty"`

	GenerationType string    `json:"generation_type,omitempty"`
	Provider       string    `json:"provider,omitempty"`
	Model          string    `json:"model,omitempty"`
	ContextUsed    string    `json:"context_used,omitempty"`
	CreatedAt      time.Time `json:"created_at"`
}

// MessageMetadata is optional and keeps existing message creation calls compatible.
type MessageMetadata struct {
	TurnID         string
	GenerationType string
	Provider       string
	Model          string
	ContextUsed    string
}
