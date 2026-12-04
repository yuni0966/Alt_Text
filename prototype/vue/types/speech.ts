// SpeechRecognition is still prefixed in some browsers and is not in TypeScript's DOM types.
export interface BrowserSpeechResult {
  readonly isFinal: boolean
  readonly length: number
  readonly [index: number]: { transcript: string; confidence: number }
}

export interface BrowserSpeechResultEvent extends Event {
  readonly resultIndex: number
  readonly results: { readonly length: number; readonly [index: number]: BrowserSpeechResult }
}

export interface BrowserSpeechErrorEvent extends Event { readonly error: string }

export interface BrowserSpeechRecognition {
  lang: string
  continuous: boolean
  interimResults: boolean
  maxAlternatives: number
  onstart: (() => void) | null
  onend: (() => void) | null
  onresult: ((event: BrowserSpeechResultEvent) => void) | null
  onerror: ((event: BrowserSpeechErrorEvent) => void) | null
  onnomatch: (() => void) | null
  start(): void
  stop(): void
  abort(): void
}

export type SpeechRecognitionConstructor = new () => BrowserSpeechRecognition

export interface RecognitionCallbacks {
  onTranscript?: (text: string) => void
  onStatus?: (message: string) => void
  onError?: (message: string) => void
  onActive?: (active: boolean) => void
}

export type SpeechCompletion = 'finished' | 'cancelled' | 'failed'

export interface SpeakOptions {
  id: string
  rate?: number
  language?: string
  onStatus?: (message: string) => void
  onError?: (message: string) => void
  onComplete?: (result: SpeechCompletion) => void
}
