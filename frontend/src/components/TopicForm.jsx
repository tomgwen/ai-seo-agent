import { useState } from 'react'
import { toast } from 'sonner'
import { api } from '../api'
import TopicIdeas from './TopicIdeas'

const MAX_KEYWORDS = 10

/**
 * 輸入表單：文章主題 + 多筆關鍵字（按 Enter 或逗號新增，可以拖曳調整順序）+ 選填的行銷設定。
 * 也可以用最上面的「自動選題」讓 AI 幫忙填。
 * 送出前先在前端檢查空欄位（Task 4）。
 */
export default function TopicForm({ disabled, onSubmit }) {
  const [topic, setTopic] = useState('')
  const [keywords, setKeywords] = useState([])
  const [keywordInput, setKeywordInput] = useState('')
  const [brand, setBrand] = useState('') // 選填：要推廣的品牌／產品
  const [cta, setCta] = useState('') // 選填：希望讀者採取的行動
  const [research, setResearch] = useState(false) // 選填：Step 1 先上網研究
  // 推薦關鍵字跟「生成文章」的流程無關，所以狀態放在表單自己裡面，不放進 pipelineReducer
  const [suggestions, setSuggestions] = useState([])
  const [suggesting, setSuggesting] = useState(false)
  const [errors, setErrors] = useState({})
  // 拖曳排序用：正在拖哪一個、拖到哪一個上面（都是關鍵字在陣列裡的位置）
  const [dragIndex, setDragIndex] = useState(null)
  const [overIndex, setOverIndex] = useState(null)

  // 把新的字加進關鍵字清單（去空白、不重複、最多 10 個）
  function addKeywords(words) {
    setKeywords((prev) => {
      const next = [...prev]
      for (const w of words.map((w) => w.trim()).filter(Boolean)) {
        if (!next.includes(w) && next.length < MAX_KEYWORDS) next.push(w)
      }
      return next
    })
    setErrors((e) => ({ ...e, keywords: undefined }))
  }

  function handleKeywordChange(e) {
    const value = e.target.value
    // 打了逗號（半形或全形）就切開：逗號前面的變成關鍵字，後面的留在輸入框
    if (/[,，]/.test(value)) {
      const parts = value.split(/[,，]/)
      addKeywords(parts.slice(0, -1))
      setKeywordInput(parts.at(-1))
    } else {
      setKeywordInput(value)
    }
  }

  function handleKeywordKeyDown(e) {
    // 注音輸入法選字時按的 Enter 不算，不然會加進打到一半的字
    if (e.nativeEvent.isComposing) return
    if (e.key === 'Enter') {
      e.preventDefault()
      addKeywords([keywordInput])
      setKeywordInput('')
    } else if (e.key === 'Backspace' && keywordInput === '' && keywords.length > 0) {
      // 輸入框是空的時候按退格，刪掉最後一個關鍵字
      setKeywords(keywords.slice(0, -1))
    }
  }

  // 把 from 位置的關鍵字搬到 to 位置（第一個是主關鍵字，所以順序有意義）
  function moveKeyword(from, to) {
    if (from === null || from === to) return
    setKeywords((prev) => {
      const next = [...prev]
      const [moved] = next.splice(from, 1) // 先拿出來
      next.splice(to, 0, moved) // 再插到新位置
      return next
    })
  }

  // 拖到某個關鍵字上面時呼叫：標記位置，並允許在這裡放下。
  // 瀏覽器預設「不能放下」，dragenter 和 dragover 都要 preventDefault 才會觸發 onDrop
  // （只處理 dragover 的話，滑鼠一移進來就馬上放開時，drop 不會觸發）
  function allowDrop(e, i) {
    if (dragIndex === null) return // 不是拖關鍵字（例如從別處拖文字進來）就不處理
    e.preventDefault()
    setOverIndex(i)
  }

  function endDrag() {
    setDragIndex(null)
    setOverIndex(null)
  }

  function removeKeyword(target) {
    setKeywords(keywords.filter((k) => k !== target))
  }

  // 自動選題：把 AI 選的主題、關鍵字、品牌、CTA 一次填進表單（使用者還可以再改）
  function applyIdea(idea) {
    setTopic(idea.topic)
    setKeywords(idea.keywords.slice(0, MAX_KEYWORDS))
    setKeywordInput('')
    setBrand(idea.brand)
    setCta(idea.cta)
    setSuggestions([]) // 舊主題的推薦關鍵字不適用了
    setErrors({})
  }

  async function handleSuggest() {
    if (!topic.trim()) {
      setErrors((e) => ({ ...e, topic: '先輸入主題，才能推薦關鍵字' }))
      return
    }
    setSuggesting(true)
    try {
      const result = await api.suggestKeywords({ topic: topic.trim(), keywords })
      setSuggestions(result.suggestions)
      if (result.suggestions.length === 0) toast.info('沒有找到新的關鍵字可以推薦')
    } catch (err) {
      toast.error(`推薦關鍵字失敗：${err.message}`)
    } finally {
      setSuggesting(false) // 成功或失敗都要把 loading 關掉
    }
  }

  // 已經加進關鍵字的推薦就不再顯示
  const visibleSuggestions = suggestions.filter((s) => !keywords.includes(s))

  function handleSubmit(e) {
    e.preventDefault()

    // 輸入框裡還沒按 Enter 的字也算進去
    const pending = keywordInput.trim()
    const allKeywords =
      pending && !keywords.includes(pending) && keywords.length < MAX_KEYWORDS
        ? [...keywords, pending]
        : keywords

    const newErrors = {}
    if (!topic.trim()) newErrors.topic = '請輸入文章主題'
    if (allKeywords.length === 0) newErrors.keywords = '請至少輸入一個關鍵字'
    setErrors(newErrors)
    if (Object.keys(newErrors).length > 0) return

    setKeywords(allKeywords)
    setKeywordInput('')
    onSubmit({ topic: topic.trim(), keywords: allKeywords, brand: brand.trim(), cta: cta.trim(), research })
  }

  return (
    <form
      onSubmit={handleSubmit}
      noValidate
      className="space-y-5 rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
    >
      <fieldset disabled={disabled} className="space-y-5">
        {/* 生成中 fieldset 是 disabled，裡面的選題按鈕也會一起被停用 */}
        <TopicIdeas onPick={applyIdea} />

        <div className="flex items-center gap-3 text-xs text-slate-400">
          <span className="h-px flex-1 bg-slate-200" />
          或自己輸入
          <span className="h-px flex-1 bg-slate-200" />
        </div>

        <div className="space-y-1.5">
          <label htmlFor="topic" className="block text-sm font-medium text-slate-700">
            文章主題
          </label>
          <input
            id="topic"
            value={topic}
            onChange={(e) => {
              setTopic(e.target.value)
              setErrors((er) => ({ ...er, topic: undefined }))
            }}
            placeholder="例如：中小企業如何用 AI 做內容行銷"
            maxLength={200}
            className={`w-full rounded-lg border px-3 py-2 outline-none focus:ring-2 focus:ring-brand-200 disabled:bg-slate-100 ${
              errors.topic ? 'border-red-400' : 'border-slate-300'
            }`}
          />
          {errors.topic && <p className="text-sm text-red-600">{errors.topic}</p>}
        </div>

        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label htmlFor="keywords" className="block text-sm font-medium text-slate-700">
              關鍵字 <span className="font-normal text-slate-400">（按 Enter 或逗號新增，拖曳調整順序，第一個是主關鍵字）</span>
            </label>
            <button
              type="button"
              onClick={handleSuggest}
              disabled={suggesting}
              className="flex items-center gap-1.5 rounded-md px-2 py-1 text-sm font-medium text-brand-600 hover:bg-brand-50 disabled:cursor-not-allowed disabled:text-slate-400"
            >
              {suggesting && (
                <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-brand-200 border-t-brand-600" />
              )}
              {suggesting ? '推薦中…' : '✨ 推薦相關關鍵字'}
            </button>
          </div>
          <div
            className={`flex flex-wrap items-center gap-2 rounded-lg border px-2 py-2 focus-within:ring-2 focus-within:ring-brand-200 ${
              errors.keywords ? 'border-red-400' : 'border-slate-300'
            } ${disabled ? 'bg-slate-100' : ''}`}
          >
            {keywords.map((kw, i) => (
              // 用瀏覽器原生的拖放（HTML5 Drag and Drop），不用另外裝套件
              <span
                key={kw}
                draggable={!disabled}
                onDragStart={(e) => {
                  setDragIndex(i)
                  e.dataTransfer.effectAllowed = 'move'
                  e.dataTransfer.setData('text/plain', kw) // Firefox 要有資料才會開始拖
                }}
                onDragEnter={(e) => allowDrop(e, i)}
                onDragOver={(e) => allowDrop(e, i)}
                onDragLeave={() => setOverIndex((o) => (o === i ? null : o))} // 移開了就拿掉提示框
                onDrop={(e) => {
                  e.preventDefault()
                  moveKeyword(dragIndex, i)
                  endDrag()
                }}
                onDragEnd={endDrag} // 放到框外或按 Esc 取消時也要清掉狀態
                title={disabled ? undefined : '拖曳調整順序'}
                className={`flex items-center gap-1 rounded-full px-2.5 py-0.5 text-sm transition ${
                  i === 0 ? 'bg-brand-600 text-white' : 'bg-brand-50 text-brand-700'
                } ${disabled ? '' : 'cursor-grab active:cursor-grabbing'} ${
                  dragIndex === i ? 'opacity-40' : ''
                } ${overIndex === i && dragIndex !== i ? 'ring-2 ring-brand-300 ring-offset-1' : ''}`}
              >
                {kw}
                <button
                  type="button"
                  onClick={() => removeKeyword(kw)}
                  aria-label={`移除 ${kw}`}
                  className="opacity-70 hover:opacity-100"
                >
                  ×
                </button>
              </span>
            ))}
            <input
              id="keywords"
              value={keywordInput}
              onChange={handleKeywordChange}
              onKeyDown={handleKeywordKeyDown}
              placeholder={keywords.length === 0 ? '例如：AI 行銷、內容策略、SEO' : ''}
              className="min-w-[8rem] flex-1 bg-transparent px-1 py-0.5 outline-none"
            />
          </div>
          {errors.keywords && <p className="text-sm text-red-600">{errors.keywords}</p>}

          {visibleSuggestions.length > 0 && (
            <div className="space-y-1.5 pt-1">
              <div className="flex flex-wrap gap-2">
                {visibleSuggestions.map((s) => (
                  <button
                    key={s}
                    type="button"
                    onClick={() => addKeywords([s])}
                    disabled={keywords.length >= MAX_KEYWORDS}
                    className="rounded-full border border-dashed border-brand-300 px-2.5 py-0.5 text-sm text-brand-700 hover:bg-brand-50 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    + {s}
                  </button>
                ))}
              </div>
              <p className="text-xs text-slate-400">AI 推測的延伸關鍵字（沒有實際搜尋量數據），點一下加入。</p>
            </div>
          )}
        </div>

        {/* 行銷設定：都是選填，沒填的話 AI 會寫一般性的結尾 */}
        <div className="space-y-3 rounded-lg bg-slate-50 p-4">
          <p className="text-sm font-medium text-slate-700">
            行銷設定 <span className="font-normal text-slate-400">（選填）</span>
          </p>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <label htmlFor="brand" className="block text-sm text-slate-600">
                要推廣的品牌／產品
              </label>
              <input
                id="brand"
                value={brand}
                onChange={(e) => setBrand(e.target.value)}
                placeholder="例如：你的品牌或產品名稱"
                maxLength={100}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 outline-none focus:ring-2 focus:ring-brand-200 disabled:bg-slate-100"
              />
            </div>
            <div className="space-y-1.5">
              <label htmlFor="cta" className="block text-sm text-slate-600">
                希望讀者採取的行動（CTA）
              </label>
              <input
                id="cta"
                value={cta}
                onChange={(e) => setCta(e.target.value)}
                placeholder="例如：預約免費諮詢"
                maxLength={200}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 outline-none focus:ring-2 focus:ring-brand-200 disabled:bg-slate-100"
              />
            </div>
          </div>
        </div>

        {/* 網路研究：Step 1 先上網看排名前面的文章，再規劃大綱 */}
        <label className="flex cursor-pointer items-start gap-3 rounded-lg border border-slate-200 p-4 hover:bg-slate-50">
          <input
            type="checkbox"
            checked={research}
            onChange={(e) => setResearch(e.target.checked)}
            className="mt-1 h-4 w-4 accent-brand-600"
          />
          <span className="space-y-0.5">
            <span className="block text-sm font-medium text-slate-700">先上網研究排名前面的文章</span>
            <span className="block text-xs text-slate-500">
              AI 會先搜尋同主題的文章，找出大家都寫了什麼、還缺什麼，再規劃大綱。
              Step 1 會多約 30 秒，費用也會多約 0.3 美元（搜尋結果很長，會占用大量 token）。
            </span>
          </span>
        </label>

        <button
          type="submit"
          className="w-full rounded-full bg-brand-600 py-3 font-semibold tracking-wide text-white transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:bg-slate-300"
        >
          {disabled ? '處理中…' : '生成文章'}
        </button>
      </fieldset>
    </form>
  )
}
