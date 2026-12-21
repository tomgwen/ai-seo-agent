import { describe, expect, it } from 'vitest'
import { initialState, isGenerating, pipelineReducer } from './pipelineReducer'

// 測試用的假資料
const outline = { title: '標題', slug: 'title', meta_description: '摘要', sections: [], research_notes: '', references: [] }
const article = { title: '標題', slug: 'title', meta_description: '摘要', html: '<h2>a</h2><p>b</p>' }
const post = { id: 1, status: 'draft', link: 'http://x', edit_link: 'http://x/edit' }

// 依序送出好幾個 action，回傳最後的狀態
const run = (...actions) => actions.reduce(pipelineReducer, initialState)

// 常用的幾個狀態
const outlining = () => run({ type: 'GENERATE', at: 1000 })
const writing = () => run({ type: 'GENERATE', at: 1000 }, { type: 'OUTLINE_SUCCESS', outline, at: 3000 })
const ready = () =>
  run(
    { type: 'GENERATE', at: 1000 },
    { type: 'OUTLINE_SUCCESS', outline, at: 3000 },
    { type: 'ARTICLE_SUCCESS', article, at: 7000 },
  )
const publishing = () => pipelineReducer(ready(), { type: 'PUBLISH' })

describe('生成流程：idle → outlining → writing → ready', () => {
  it('GENERATE：開始 Step 1，並記錄開始時間', () => {
    const s = outlining()
    expect(s.status).toBe('outlining')
    expect(s.timing).toEqual({ outlineStartedAt: 1000, writeStartedAt: null, finishedAt: null })
  })

  it('OUTLINE_SUCCESS：存下大綱，進入 Step 2', () => {
    const s = writing()
    expect(s.status).toBe('writing')
    expect(s.outline).toBe(outline)
    expect(s.timing.writeStartedAt).toBe(3000)
  })

  it('ARTICLE_SUCCESS：存下文章，生成完成', () => {
    const s = ready()
    expect(s.status).toBe('ready')
    expect(s.article).toBe(article)
    expect(s.outline).toBe(outline) // 大綱還在，可以展開來看
    expect(s.timing.finishedAt).toBe(7000)
  })

  it('重新 GENERATE 會清掉上一輪的結果', () => {
    const s = pipelineReducer(ready(), { type: 'GENERATE', at: 9000 })
    expect(s).toEqual({ ...initialState, status: 'outlining', timing: { ...initialState.timing, outlineStartedAt: 9000 } })
  })
})

describe('生成失敗', () => {
  it('Step 1 失敗：記錄是哪一步、錯誤訊息和結束時間', () => {
    const s = pipelineReducer(outlining(), { type: 'GENERATE_FAIL', step: 'outline', error: 'Claude 逾時', at: 2000 })
    expect(s.status).toBe('failed')
    expect(s.failedStep).toBe('outline')
    expect(s.error).toBe('Claude 逾時')
    expect(s.timing.finishedAt).toBe(2000)
  })

  it('Step 2 失敗：大綱還在', () => {
    const s = pipelineReducer(writing(), { type: 'GENERATE_FAIL', step: 'article', error: '格式錯誤', at: 5000 })
    expect(s.status).toBe('failed')
    expect(s.failedStep).toBe('article')
    expect(s.outline).toBe(outline)
  })

  it('失敗後可以直接再按一次生成', () => {
    const failed = pipelineReducer(outlining(), { type: 'GENERATE_FAIL', step: 'outline', error: 'x', at: 2000 })
    const s = pipelineReducer(failed, { type: 'GENERATE', at: 3000 })
    expect(s.status).toBe('outlining')
    expect(s.error).toBeNull()
    expect(s.failedStep).toBeNull()
  })
})

describe('發布流程：ready → publishing → published', () => {
  it('PUBLISH：進入發布中，並清掉上一次的錯誤', () => {
    const failedOnce = pipelineReducer(publishing(), { type: 'PUBLISH_FAIL', error: '密碼錯誤' })
    const s = pipelineReducer(failedOnce, { type: 'PUBLISH' })
    expect(s.status).toBe('publishing')
    expect(s.error).toBeNull()
  })

  it('PUBLISH_SUCCESS：存下發布結果', () => {
    const s = pipelineReducer(publishing(), { type: 'PUBLISH_SUCCESS', post })
    expect(s.status).toBe('published')
    expect(s.post).toBe(post)
  })

  it('PUBLISH_FAIL：退回 ready，文章不會不見', () => {
    const s = pipelineReducer(publishing(), { type: 'PUBLISH_FAIL', error: 'WordPress 帳號或應用程式密碼錯誤' })
    expect(s.status).toBe('ready')
    expect(s.article).toBe(article)
    expect(s.error).toBe('WordPress 帳號或應用程式密碼錯誤')
  })
})

describe('在錯誤的狀態收到 action：直接忽略（回傳原本的 state）', () => {
  // 例如過時的 API 回應晚到，不能把畫面改亂
  const cases = [
    ['idle 收到 OUTLINE_SUCCESS', () => initialState, { type: 'OUTLINE_SUCCESS', outline, at: 1 }],
    ['outlining 收到 ARTICLE_SUCCESS', outlining, { type: 'ARTICLE_SUCCESS', article, at: 1 }],
    ['writing 收到 OUTLINE_SUCCESS', writing, { type: 'OUTLINE_SUCCESS', outline, at: 1 }],
    ['ready 收到 GENERATE_FAIL', ready, { type: 'GENERATE_FAIL', step: 'article', error: 'x', at: 1 }],
    ['生成中收到 PUBLISH', writing, { type: 'PUBLISH' }],
    ['ready 收到 PUBLISH_SUCCESS', ready, { type: 'PUBLISH_SUCCESS', post }],
    ['ready 收到 PUBLISH_FAIL', ready, { type: 'PUBLISH_FAIL', error: 'x' }],
  ]

  it.each(cases)('%s', (_, makeState, action) => {
    const before = makeState()
    expect(pipelineReducer(before, action)).toBe(before)
  })
})

it('reducer 不會改到傳進來的 state（純函式）', () => {
  const before = writing()
  const snapshot = structuredClone(before)
  pipelineReducer(before, { type: 'ARTICLE_SUCCESS', article, at: 7000 })
  expect(before).toEqual(snapshot)
})

it('未知的 action 會丟錯誤，打錯字馬上發現', () => {
  expect(() => pipelineReducer(initialState, { type: 'GENRATE' })).toThrow('未知的 action')
})

it('isGenerating：只有 outlining 和 writing 算生成中', () => {
  const statuses = ['idle', 'outlining', 'writing', 'ready', 'publishing', 'published', 'failed']
  expect(statuses.filter(isGenerating)).toEqual(['outlining', 'writing'])
})
