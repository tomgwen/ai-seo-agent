// 中文字要用 [...text] 算，才不會把 emoji 這類字元算成 2 個字；
// 預設空字串：萬一後端少給欄位，也不會讓整個畫面當掉
const charCount = (text = '') => [...text].length

/**
 * 文章預覽卡片 + 發布按鈕。
 * 最上面先模擬文章出現在 Google 搜尋結果的樣子（標題、網址代稱、摘要）。
 */
export default function ArticlePreview({ article, status, post, onPublish }) {
  const publishing = status === 'publishing'
  const published = status === 'published'
  const descLength = charCount(article.meta_description)

  return (
    <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
      <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3">
        <h2 className="font-semibold text-slate-700">文章預覽</h2>
        <button
          onClick={onPublish}
          disabled={publishing || published}
          className="flex items-center gap-2 rounded-full bg-brand-600 px-5 py-2 text-sm font-semibold text-white transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:bg-slate-300"
        >
          {publishing && (
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-slate-400 border-t-white" />
          )}
          {published ? '已發布 ✓' : publishing ? '發布中…' : '發布到 WordPress'}
        </button>
      </div>

      {published && post && (
        <div className="border-b border-green-200 bg-green-50 px-5 py-3 text-sm text-green-800">
          已存成 WordPress 草稿（ID {post.id}），網址代稱和摘要也一起寫入了。
          <a href={post.edit_link} target="_blank" rel="noreferrer" className="ml-1 font-medium underline">
            到後台查看 →
          </a>
        </div>
      )}

      {/* 搜尋結果預覽：讓使用者發布前先確認標題、網址、摘要 */}
      <div className="border-b border-slate-200 bg-slate-50 px-5 py-4">
        <p className="mb-2 text-xs font-medium tracking-wide text-slate-500">搜尋結果預覽</p>
        <div className="space-y-1 rounded-lg border border-slate-200 bg-white p-4">
          <p className="truncate text-sm text-slate-500">你的網站 › {article.slug}</p>
          <p className="text-lg leading-snug text-blue-800">{article.title}</p>
          <p className="text-sm leading-relaxed text-slate-600">{article.meta_description}</p>
        </div>
        <p className="mt-2 text-xs text-slate-400">
          標題 {charCount(article.title)} 字・摘要{' '}
          <span className={descLength > 120 ? 'font-medium text-amber-600' : ''}>{descLength} 字</span>
          （建議 80–120 字）・網址代稱 /{article.slug}/
        </p>
      </div>

      {/* html 已經在後端用 nh3 白名單清洗過（只留 h1/h2/p/ul/li/strong），才能安全地直接渲染 */}
      <article className="article-preview px-6 py-5" dangerouslySetInnerHTML={{ __html: article.html }} />
    </section>
  )
}
