export const chatPreferencesKey = 'circuit-chat.preferences';
const defaults = Object.freeze({reader: 'rvss', spelling: 'browser', mode: 'toolVSS'});
const readers = ['rvss', 'brainvss'];
const spellingModes = ['off', 'browser', 'symbolic'];

function checked(preferences) {
  return {
    ...(preferences?.apiSyntax===true?{apiSyntax:true}:{}),
    mode: ['toolVSS','wireVSS','toolLLM','apiLLM'].includes(preferences?.mode) ? preferences.mode : defaults.mode,
    reader: readers.includes(preferences?.reader) ? preferences.reader : defaults.reader,
    spelling: spellingModes.includes(preferences?.spelling) ? preferences.spelling : defaults.spelling,
  };
}

export function readChatPreferences(storage) {
  try {
    return checked(JSON.parse((storage ?? globalThis.localStorage).getItem(chatPreferencesKey)));
  } catch {
    return {...defaults};
  }
}

export function saveChatPreferences(preferences, storage) {
  try {
    (storage ?? globalThis.localStorage).setItem(chatPreferencesKey, JSON.stringify(checked(preferences)));
    return true;
  } catch {
    return false;
  }
}
