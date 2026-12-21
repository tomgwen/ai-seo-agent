/**
 * 把 reducer 記錄的時間點換算成每一步花了多久。純函式，方便測試。
 *
 * timing：{ outlineStartedAt, writeStartedAt, finishedAt }（毫秒，還沒發生就是 null）
 * now：現在時間。進行中的步驟還沒有結束時間，就先用 now 算「已經過了多久」
 * 回傳 { outline, article }（毫秒），還沒開始的步驟是 null
 */
export function stepDurations(timing, now) {
  const { outlineStartedAt, writeStartedAt, finishedAt } = timing
  // Math.max：計時器剛啟動時 now 可能比開始時間舊一點點，不要出現負數
  const elapsed = (start, end) => (start == null ? null : Math.max(0, end - start))
  return {
    // Step 1 在 Step 2 開始時結束；Step 1 就失敗的話，結束時間是 finishedAt
    outline: elapsed(outlineStartedAt, writeStartedAt ?? finishedAt ?? now),
    article: elapsed(writeStartedAt, finishedAt ?? now),
  }
}

/** 10 秒以內顯示到小數點一位（1.5 秒），之後顯示整數（17 秒） */
export function formatSeconds(ms) {
  const seconds = ms / 1000
  return seconds < 10 ? `${seconds.toFixed(1)} 秒` : `${Math.round(seconds)} 秒`
}
