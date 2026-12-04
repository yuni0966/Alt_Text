package domain

// GenerateOutput represents the complete application-level result.
//
// In addition to generated Alt Text, it exposes the conversation and
// persisted message identifiers created during the generation workflow.
type GenerateOutput struct {
	GenerationType     string `json:"generation_type"`
	ImageID            string `json:"image_id"`
	ImageURL           string `json:"image_url"`
	ConversationID     string `json:"conversation_id"`
	AltText            string `json:"alt_text"`
	Provider           string `json:"provider"`
	Model              string `json:"model"`
	UserMessageID      string `json:"user_message_id"`
	AssistantMessageID string `json:"assistant_message_id"`
}
