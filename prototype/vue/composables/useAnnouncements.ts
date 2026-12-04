import { nextTick, ref } from 'vue'
export function useAnnouncements() {
  const statusMessage = ref(''), error = ref('')
  let statusVersion = 0, errorVersion = 0
  async function announce(message: string): Promise<void> {
    const version = ++statusVersion
    statusMessage.value = ''
    await nextTick()
    if (version === statusVersion) statusMessage.value = message
  }
  async function showError(message: string): Promise<void> {
    const version = ++errorVersion
    error.value = ''
    await nextTick()
    if (version === errorVersion) error.value = message
  }
  return { statusMessage, error, announce, showError }
}
