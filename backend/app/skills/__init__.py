"""Skill Pipeline：每個 skill 是一個獨立的步驟，各自管自己的 prompt、呼叫、驗證。"""

from ..schemas import TopicRequest


def user_context(req: TopicRequest) -> str:
    """把使用者的輸入整理成給模型看的區塊，兩個 skill 共用。

    用 XML 標籤把輸入包起來，模型比較不會把輸入內容誤當成指令。
    品牌和行動呼籲是選填，沒填就不放，模型會自己寫一般性的結尾。
    """
    lines = [
        f"<topic>{req.topic}</topic>",
        f"<keywords>{'、'.join(req.keywords)}</keywords>",
    ]
    if req.brand:
        lines.append(f"<brand>{req.brand}</brand>")
    if req.cta:
        lines.append(f"<cta>{req.cta}</cta>")
    return "\n".join(lines)
