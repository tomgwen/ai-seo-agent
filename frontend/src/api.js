/**
 * 呼叫後端的函式。所有錯誤都會變成「訊息是中文的 Error」丟出去，
 * 讓 App.jsx 用同一種方式 catch、顯示在 Toast。
 */

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

async function postJSON(path, body) {
  let res
  try {
    res = await fetch(`${BASE_URL}${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
  } catch {
    // fetch 只有在「網路層」失敗時才會 throw：後端沒開、被 CORS 擋掉
    throw new Error('連不到後端伺服器，請確認後端有啟動')
  }

  // 注意：HTTP 400、502 這類錯誤 fetch 不會 throw，要自己檢查 res.ok
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    throw new Error(readErrorMessage(data, res.status))
  }
  return data
}

function readErrorMessage(data, status) {
  const detail = data?.detail
  // 我們自己的錯誤（502）：detail 是中文字串
  if (typeof detail === 'string') return detail
  // FastAPI 的格式驗證錯誤（422）：detail 是陣列
  if (Array.isArray(detail) && detail.length > 0) {
    return `輸入格式錯誤：${detail.map((d) => d.msg).join('；')}`
  }
  return `伺服器錯誤（HTTP ${status}）`
}

export const api = {
  /** Step 1：大綱規劃 */
  createOutline: ({ topic, keywords }) => postJSON('/api/outline', { topic, keywords }),

  /** Step 2：內文生成，把 Step 1 的大綱放進 payload */
  createArticle: ({ topic, keywords, outline }) =>
    postJSON('/api/article', { topic, keywords, outline }),

  /** 發布到 WordPress（草稿） */
  publish: ({ title, html }) => postJSON('/api/publish', { title, html }),
}
