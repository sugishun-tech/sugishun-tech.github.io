export const APP_NAME = 'tonegawa';
export const VERSION = '1.1.2';
export const AUTHOR = '125d1270811ffb7d9a4ac82a8689780bde22ab9f79e608df23a11683eee5d960';
export const RELAY = 'wss://relay-jp.nostr.wirednet.jp/';
export const POST_KINDS = Object.freeze([1]);
export const PAGE_SIZE = 30;
export const DESCRIPTION = '俺の、俺による、俺のための情報を掲示する場。';
export const LIMITS = Object.freeze({
  page: PAGE_SIZE, eventBytes: 262144, listEventBytes: 262144, frameBytes: 1048576,
  tags: 10000, listTags: 10000, requestTimeout: 12000, connectionTimeout: 10000,
  idleTimeout: 30000, maxPageLimit: 1600, upwardQueries: 6, pageRepairs: 2,
  relayMaxLimit: 100, requestBytes: 1024,
});
