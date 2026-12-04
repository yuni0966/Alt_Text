package domain

// Exchange contains only identifiers, so deletion can discard message content
// while retaining enough information to safely retry file cleanup.
type Exchange struct {
	ConversationID string
	MessageIDs     []string
	TurnIDs        []string
	ImageIDs       []string
}

// ExchangeMessage is the minimal, chronological metadata needed to group both
// new agent turns and historical messages that predate turn IDs.
type ExchangeMessage struct {
	ID                string
	Role              MessageRole
	TurnID            string
	ImageID           string
	DeletedExchangeID string
}

func ResolveExchange(conversationID, messageID string, messages []ExchangeMessage) (Exchange, error) {
	anchor := -1
	for i, m := range messages {
		if m.ID == messageID {
			anchor = i
			break
		}
	}
	if anchor < 0 {
		return Exchange{}, ErrMessageNotFound
	}
	m := messages[anchor]
	if m.Role != MessageRoleUser && m.Role != MessageRoleAssistant {
		return Exchange{}, ErrMessageNotFound
	}
	selected := []ExchangeMessage{}
	switch {
	case m.DeletedExchangeID != "":
		for _, item := range messages {
			if item.DeletedExchangeID == m.DeletedExchangeID {
				selected = append(selected, item)
			}
		}
	case m.TurnID != "":
		for _, item := range messages {
			if item.TurnID == m.TurnID && item.DeletedExchangeID == "" {
				selected = append(selected, item)
			}
		}
	default:
		start := anchor
		// Never cross a system message, a modern turn, or a deleted exchange.
		if m.Role == MessageRoleAssistant {
			for start > 0 && messages[start].Role == MessageRoleAssistant {
				previous := messages[start-1]
				if previous.TurnID != "" || previous.DeletedExchangeID != "" || (previous.Role != MessageRoleUser && previous.Role != MessageRoleAssistant) {
					break
				}
				start--
			}
		}
		if messages[start].Role != MessageRoleUser {
			// An orphan answer has no reliably identifiable question.
			selected = append(selected, m)
		} else {
			selected = append(selected, messages[start])
			for i := start + 1; i < len(messages); i++ {
				item := messages[i]
				if item.Role != MessageRoleAssistant || item.TurnID != "" || item.DeletedExchangeID != "" {
					break
				}
				selected = append(selected, item)
			}
		}
	}
	result := Exchange{ConversationID: conversationID, MessageIDs: []string{}, TurnIDs: []string{}, ImageIDs: []string{}}
	seenTurns, seenImages := map[string]bool{}, map[string]bool{}
	for _, item := range selected {
		result.MessageIDs = append(result.MessageIDs, item.ID)
		if item.TurnID != "" && !seenTurns[item.TurnID] {
			result.TurnIDs = append(result.TurnIDs, item.TurnID)
			seenTurns[item.TurnID] = true
		}
		if item.ImageID != "" && !seenImages[item.ImageID] {
			result.ImageIDs = append(result.ImageIDs, item.ImageID)
			seenImages[item.ImageID] = true
		}
	}
	return result, nil
}
