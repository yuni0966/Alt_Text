import { onBeforeUnmount, readonly, ref } from 'vue'
import type { BrowserSpeechRecognition, RecognitionCallbacks, SpeechRecognitionConstructor } from '../types/speech'

function recognitionConstructor(): SpeechRecognitionConstructor | undefined {
  if (typeof window === 'undefined' || !window.isSecureContext) return undefined
  const browser = window as Window & {
    SpeechRecognition?: SpeechRecognitionConstructor
    webkitSpeechRecognition?: SpeechRecognitionConstructor
  }
  return browser.SpeechRecognition ?? browser.webkitSpeechRecognition
}

function recognitionError(code: string): string {
  switch (code) {
    case 'not-allowed':
      return 'Microphone permission was denied. Allow microphone access in your browser settings, or type your question.'
    case 'service-not-allowed':
      return 'Your browser cannot use its speech recognition service. Type your question, or try another supported browser.'
    case 'audio-capture':
      return 'The microphone could not be accessed. Check that it is connected and available, or type your question.'
    case 'network':
      return 'The speech recognition service could not be reached. Check your connection and try again, or type your question.'
    case 'no-speech':
      return 'No speech was detected. Try Speak question again, or type your question.'
    case 'language-not-supported':
      return 'Your browser does not support recognition in this language. Select another speech language or type your question.'
    default:
      return 'Speech recognition failed. Your existing question is unchanged. Try again, or type your question.'
  }
}

export function useSpeechRecognition(callbacks: RecognitionCallbacks = {}) {
  const supported = ref(!!recognitionConstructor())
  const active = ref(false)
  const listening = ref(false)
  const interimTranscript = ref('')
  let recognition: BrowserSpeechRecognition | null = null
  let receivedFinal = false
  let stoppedByUser = false
  let failed = false
  let stopTimer: ReturnType<typeof setTimeout> | undefined

  function setActive(value: boolean): void {
    active.value = value
    callbacks.onActive?.(value)
  }

  function release(): void {
    clearTimeout(stopTimer)
    stopTimer = undefined
    if (recognition) {
      recognition.onstart = null
      recognition.onresult = null
      recognition.onerror = null
      recognition.onnomatch = null
      recognition.onend = null
    }
    recognition = null
    interimTranscript.value = ''
    listening.value = false
    if (active.value) setActive(false)
  }

  function start(language = 'en-US'): void {
    if (active.value) return
    const Constructor = recognitionConstructor()
    supported.value = !!Constructor
    if (!Constructor) {
      callbacks.onError?.('Voice input is unavailable in this browser. You can still type and send your question.')
      return
    }
    callbacks.onError?.('')
    receivedFinal = false
    stoppedByUser = false
    failed = false
    const finalIndexes = new Set<number>()
    let session: BrowserSpeechRecognition
    try {
      session = new Constructor()
      recognition = session
      session.lang = language
      session.continuous = false
      session.interimResults = true
      session.maxAlternatives = 1
      session.onstart = () => {
        if (recognition !== session) return
        listening.value = true
        callbacks.onStatus?.('Voice input started. Speak your question, then stop to review it. Press Escape to stop.')
      }
      session.onresult = (event) => {
        if (recognition !== session || failed) return
        const interim: string[] = []
        const complete: string[] = []
        for (let i = 0; i < event.results.length; i += 1) {
          const result = event.results[i]
          const text = result?.[0]?.transcript.trim()
          if (!text || !result) continue
          if (result.isFinal && !finalIndexes.has(i)) {
            finalIndexes.add(i)
            complete.push(text)
          } else if (!result.isFinal) {
            interim.push(text)
          }
        }
        interimTranscript.value = interim.join(' ')
        if (complete.length) {
          receivedFinal = true
          callbacks.onTranscript?.(complete.join(' '))
          callbacks.onStatus?.('Speech recognised. Review or edit your question before choosing Send.')
        }
      }
      session.onerror = (event) => {
        if (recognition !== session) return
        failed = true
        if (event.error === 'aborted') callbacks.onStatus?.('Voice input stopped. You can edit or type your question.')
        else callbacks.onError?.(recognitionError(event.error))
        release()
      }
      session.onnomatch = () => {
        if (recognition !== session) return
        failed = true
        callbacks.onError?.('Speech was not recognised clearly. Try again, or type your question.')
      }
      session.onend = () => {
        if (recognition !== session) return
        if (!failed) {
          if (receivedFinal) callbacks.onStatus?.('Voice input stopped. Speech recognised; review or edit your question before choosing Send.')
          else if (stoppedByUser) callbacks.onStatus?.('Voice input stopped. No recognised text was added. You can type your question.')
          else callbacks.onError?.('No speech was recognised. Try Speak question again, or type your question.')
        }
        release()
      }
      setActive(true)
      callbacks.onStatus?.('Starting voice input. Your browser may ask for microphone permission.')
      session.start()
    } catch (error) {
      release()
      const code = error instanceof DOMException && error.name === 'NotAllowedError' ? 'not-allowed' : 'unknown'
      callbacks.onError?.(recognitionError(code))
    }
  }

  function stop(): void {
    if (!recognition || !active.value) return
    stoppedByUser = true
    listening.value = false
    callbacks.onStatus?.('Stopping voice input. Waiting for recognised text.')
    try {
      recognition.stop()
      // A service failure must not leave the request locked in a listening state.
      if (recognition) stopTimer = setTimeout(() => cancel(), 5000)
    } catch {
      cancel()
    }
  }

  function cancel(announce = true): void {
    const session = recognition
    release()
    try { session?.abort() } catch { /* The browser may already have closed this session. */ }
    if (session && announce) callbacks.onStatus?.('Voice input stopped. You can edit or type your question.')
  }

  onBeforeUnmount(() => cancel(false))
  return { supported: readonly(supported), active: readonly(active), listening: readonly(listening), interimTranscript: readonly(interimTranscript), start, stop, cancel }
}
