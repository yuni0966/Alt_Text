# Image Q&A · Selected Go and Vue components

The full team prototype used Go/Gin, MongoDB and Vue. It supported image questions, contextual follow-ups, conversation history and speech interaction. This standalone extract focuses on logic a reviewer can examine without a database or model provider. The original application repository stays private.

```mermaid
flowchart LR
    A[Vue question and speech UI] --> B[Go HTTP handlers]
    B --> C[Image validation]
    B --> D[Context builder]
    E[Conversation history and preferences] --> D
    C --> F[Vision model adapter]
    D --> F
    F --> G[Reply and conversation update]
    G --> A
```

The diagram shows the original system. The extract contains the following components.

* [Context assembly](internal/modules/contextbuilder/service/service.go) bounds history length and preserves recent context. Tests include Unicode text and user preferences.
* [Exchange grouping](internal/modules/conversation/domain/exchange.go) resolves questions and replies across older records and explicit turn IDs. Tests prevent crossing exchange boundaries.
* [Image checks](internal/modules/image/domain/image.go) apply a byte limit and inspect the content signature. The [generation test](internal/modules/generation/domain/image_test.go) exercises invalid and oversized inputs.
* [Vue announcements](vue/composables/useAnnouncements.ts) and [speech input](vue/composables/useSpeechRecognition.ts) illustrate accessibility behavior. These are source excerpts requiring a Vue host.

From this directory run `go test -count=1 ./...` with Go 1.25+. The reduced module uses the standard library. The earlier team delivery recorded 32 passing top-level Go tests across 13 passing packages and 15 simulated voice scenarios. Those counts describe the full application. The tests here exercise a smaller subset.

Source provenance: English team snapshot based on revision `ccb9c1a3455df3f8ace18a81ad7e4d89e25f9d67`. See [license](LICENSE). No customer media, database or hosted model configuration is included.
