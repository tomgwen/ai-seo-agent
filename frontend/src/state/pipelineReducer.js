/**
 * 整個流程的狀態機。「狀態怎麼轉移」全部只寫在這裡。
 *
 * status 只有一個值，不用好幾個 isLoading / isDone 布林值，
 * 這樣就不會出現「isLoading 是 true，isDone 也是 true」這種不可能的組合。
 *
 *   idle        還沒開始
 *   outlining   Step 1：規劃大綱中
 *   writing     Step 2：撰寫內文中
 *   ready       文章生成完成，可以預覽、發布
 *   publishing  發布到 WordPress 中
 *   published   已發布成草稿
 *   failed      生成失敗（failedStep 記錄是哪一步）
 *
 * reducer 必須是純函式（同樣的輸入一定得到同樣的輸出），所以裡面不呼叫 Date.now()。
 * 時間由 App.jsx 在 dispatch 時放進 action.at 傳進來。
 */
export const initialState = {
  status: 'idle',
  outline: null, // Step 1 的結果，Step 2 要用
  article: null, // Step 2 的結果 { title, slug, meta_description, html }
  post: null, // 發布結果 { id, link, edit_link }
  failedStep: null, // 'outline' | 'article'
  error: null,
  // 每一步開始和結束的時間（毫秒），給進度條顯示秒數用
  timing: { outlineStartedAt: null, writeStartedAt: null, finishedAt: null },
}

export function pipelineReducer(state, action) {
  switch (action.type) {
    case 'GENERATE':
      // 開始（或重新）生成：清掉上一輪的所有結果
      return {
        ...initialState,
        status: 'outlining',
        timing: { ...initialState.timing, outlineStartedAt: action.at },
      }

    case 'OUTLINE_SUCCESS':
      // 只有在 outlining 時才接受，避免過時的回應改到狀態
      if (state.status !== 'outlining') return state
      return {
        ...state,
        status: 'writing',
        outline: action.outline,
        timing: { ...state.timing, writeStartedAt: action.at },
      }

    case 'ARTICLE_SUCCESS':
      if (state.status !== 'writing') return state
      return {
        ...state,
        status: 'ready',
        article: action.article,
        timing: { ...state.timing, finishedAt: action.at },
      }

    case 'GENERATE_FAIL':
      // 只有生成中才會失敗；其他狀態收到就忽略
      if (!isGenerating(state.status)) return state
      return {
        ...state,
        status: 'failed',
        failedStep: action.step,
        error: action.error,
        timing: { ...state.timing, finishedAt: action.at },
      }

    case 'PUBLISH':
      if (state.status !== 'ready') return state
      return { ...state, status: 'publishing', error: null }

    case 'PUBLISH_SUCCESS':
      if (state.status !== 'publishing') return state
      return { ...state, status: 'published', post: action.post }

    case 'PUBLISH_FAIL':
      // 退回 ready：文章還在，修正 WordPress 設定後可以再按一次
      if (state.status !== 'publishing') return state
      return { ...state, status: 'ready', error: action.error }

    default:
      throw new Error(`未知的 action：${action.type}`)
  }
}

export function isGenerating(status) {
  return status === 'outlining' || status === 'writing'
}
