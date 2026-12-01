export const DATE_QUERY = 'date';
const DAY_SECONDS = 86400;
const JST_OFFSET = 9 * 3600;

/** A calendar date in the same JST timezone used by every post timestamp. */
export function parseDate(value = '') {
  if (typeof value !== 'string') throw new TypeError('日付はYYYYMMDDの8桁で指定する。例：20260102');
  const text = value.trim();
  if (!text) return null;
  if (!/^[0-9]{8}$/.test(text)) throw new RangeError('日付はYYYYMMDDの8桁で指定する。例：20260102');
  const year = Number(text.slice(0, 4)), month = Number(text.slice(4, 6)), day = Number(text.slice(6, 8));
  // setUTCFullYear avoids Date.UTC's special interpretation of years 00–99.
  const midnight = new Date(0);
  midnight.setUTCFullYear(year, month - 1, day);
  midnight.setUTCHours(0, 0, 0, 0);
  if (year < 1 || midnight.getUTCFullYear() !== year || midnight.getUTCMonth() !== month - 1 || midnight.getUTCDate() !== day) {
    throw new RangeError('存在しない日付。年月日を確認して指定する。');
  }
  const since = midnight.getTime() / 1000 - JST_OFFSET;
  return Object.freeze({value: text, label: `${text.slice(0, 4)}/${text.slice(4, 6)}/${text.slice(6, 8)}`,
    since: Math.max(0, since), until: since + DAY_SECONDS - 1});
}

export function dateFromSearch(search = '') {
  const values = new URLSearchParams(search).getAll(DATE_QUERY);
  if (values.length > 1) throw new RangeError('dateは1つだけ指定する。例：?date=20260102');
  return parseDate(values[0] ?? '');
}
