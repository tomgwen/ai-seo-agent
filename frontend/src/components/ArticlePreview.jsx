/**
 * 文章預覽卡片 + 發布按鈕。
 */
export default function ArticlePreview({ article, status, post, onPublish }) {
  const publishing = status === 'publishing'
  const published = status === 'published'

  return (
    <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
      <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3">
        <h2 className="font-semibold text-slate-700">文章預覽</h2>
        <button
          onClick={onPublish}
          disabled={publishing || published}
          className="flex items-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-700 disabled:cursor-not-allowed disabled:bg-slate-300"
        >
          {publishing && (
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-slate-400 border-t-white" />
          )}
          {published ? '已發布 ✓' : publishing ? '發布中…' : '發布到 WordPress'}
        </button>
      </div>

      {published && post && (
        <div className="border-b border-green-200 bg-green-50 px-5 py-3 text-sm text-green-800">
          已存成 WordPress 草稿（ID {post.id}）。
          <a href={post.edit_link} target="_blank" rel="noreferrer" className="ml-1 font-medium underline">
            到後台查看 →
          </a>
        </div>
      )}

      {/* html 已經在後端用 nh3 白名單清洗過（只留 h1/h2/p/ul/li/strong），才能安全地直接渲染 */}
      <article className="article-preview px-6 py-5" dangerouslySetInnerHTML={{ __html: article.html }} />
    </section>
  )
}
