package domain

type Message struct{ Role, Text, ImageID, ContextUsed string }
type Preferences struct {
	Verbosity  string
	Priorities []string
}
type Request struct{ ConversationID, UserID, Task string }
type Context struct {
	History     []Message
	Task        string
	Preferences Preferences
}
