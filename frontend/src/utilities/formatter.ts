const INDIA_TIME_ZONE = 'Asia/Kolkata';

/** Formats numbers and times the same way on every page. */
export class Formatter {
  private readonly clock = new Intl.DateTimeFormat('en-IN', {
    timeZone: INDIA_TIME_ZONE,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  });

  private readonly dayAndClock = new Intl.DateTimeFormat('en-IN', {
    timeZone: INDIA_TIME_ZONE,
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  });

  /**
   * Formats a moment as an India clock time.
   * @param isoText The moment as ISO 8601.
   * @returns Such as "09:15:02".
   */
  time(isoText: string): string {
    const moment = new Date(isoText);
    if (Number.isNaN(moment.getTime())) {
      return isoText;
    }
    return this.clock.format(moment);
  }

  /**
   * Formats a moment as an India day and time.
   * @param isoText The moment as ISO 8601.
   * @returns Such as "17 Oct, 12:51".
   */
  dayTime(isoText: string): string {
    const moment = new Date(isoText);
    if (Number.isNaN(moment.getTime())) {
      return isoText;
    }
    return this.dayAndClock.format(moment);
  }

  /**
   * A file's size in the unit a person reads easily.
   * @param bytes The size in bytes.
   * @returns Such as "240 KB" or "3.1 MB".
   */
  fileSize(bytes: number): string {
    if (bytes < 1024 * 1024) {
      return `${Math.max(1, Math.round(bytes / 1024))} KB`;
    }
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }

  /**
   * A count of tokens, shortened the way Claude Code shows it.
   * @param tokens The count.
   * @returns Such as "924", "46.4k" or "1M".
   */
  tokenCount(tokens: number): string {
    if (tokens < 1000) {
      return String(Math.round(tokens));
    }
    if (tokens < 1000000) {
      return `${this.oneDecimal(tokens / 1000)}k`;
    }
    return `${this.oneDecimal(tokens / 1000000)}M`;
  }

  /**
   * A share of a whole as a percentage with one decimal.
   * @param part The part.
   * @param whole The whole.
   * @returns Such as "4.6%", or "—" when the whole is zero.
   */
  share(part: number, whole: number): string {
    if (whole <= 0) {
      return '—';
    }
    return `${(100 * part / whole).toFixed(1)}%`;
  }

  /**
   * A number with at most one decimal, without a trailing ".0".
   * @param value The number.
   * @returns Such as "46.4" or "6".
   */
  private oneDecimal(value: number): string {
    const text = value.toFixed(1);
    return text.endsWith('.0') ? text.slice(0, -2) : text;
  }
}

export const formatter = new Formatter();
