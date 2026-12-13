# utils/text_utils.py - 文本处理工具

import re
import jieba
from typing import List, Tuple, Optional


class TextUtils:
    """文本处理工具类"""

    # 日常废话模式：每条都允许可选主语前缀（我/我们/俺/咱）和可选句末语气词（了/啦/啊），
    # 否则“我刚吃完饭”这种带主语的说法会漏网
    DAILY_PATTERNS = [
        r'^(我们|我|俺|咱)?(刚|才)?吃(了|完|过)?(个|了)?饭(了|啦|啊)?$',
        r'^(我们|我|俺|咱)?(刚|才)?喝(了|完|过)?(个|了)?水(了|啦|啊)?$',
        r'^(我们|我|俺|咱)?(刚|才)?去(了|过)?(个|了)?厕所(了|啦|啊)?$',
        r'^(我们|我|俺|咱)?(刚|才)?洗(了|过)?(个|了)?澡(了|啦|啊)?$',
        r'^(我们|我|俺|咱)?(好|很)?(无聊|困|累|饿|渴)(了|啦|啊)?$',
        r'^(我们|我|俺|咱)?(今天|昨天|明天)?(天气|心情)(好|不好|还行)(了|啦|啊)?$',
    ]

    # 停用词
    STOPWORDS = {
        '的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个',
        '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好',
        '自己', '来', '这', '那', '它', '她', '他', '们', '决定', '因为', '所以', '但是',
        '因此', '于是', '最终', '还是', '不过', '只是', '而且', '并且', '或者', '然后',
        '之后', '以前', '以后', '现在', '已经', '正在', '将要', '可能', '应该', '必须',
        '可以', '需要', '觉得', '认为', '希望', '想要', '能够', '愿意', '一定', '根本',
        '非常', '特别', '十分', '比较', '大概', '大约', '左右', '上下', '前后', '内外',
        '中间', '里面', '外面', '上面', '下面', '前面', '后面', '这边', '那边', '这时候',
        '那时候', '为什么', '怎么', '怎样', '什么', '哪里', '哪个'
    }

    # 决策信号词
    DECISION_WORDS = {'决定', '因为', '所以', '但是', '因此', '于是', '最终', '选择', '确定', '确认', '同意', '拒绝', '批准', '否决'}

    # 情绪关键词
    EMOTION_KEYWORDS = {
        '开心': '开心', '高兴': '开心', '快乐': '开心',
        '生气': '生气', '愤怒': '生气',
        '难过': '难过', '伤心': '难过', '委屈': '委屈',
        '焦虑': '焦虑', '紧张': '紧张', '担心': '焦虑',
        '放松': '放松', '平静': '放松'
    }

    # 时间关键词
    TIME_KEYWORDS = {'今天', '昨天', '明天', '周末', '周一', '周二', '周三', '周四', '周五', '周六', '周日', '上午', '下午', '晚上', '半夜'}

    def is_daily_chat(self, text: str) -> bool:
        """判断是否是日常废话"""
        if not text or len(text.strip()) < 3:
            return True
        for pattern in self.DAILY_PATTERNS:
            if re.search(pattern, text):
                return True
        return False

    def extract_keywords(self, text: str) -> List[str]:
        """提取关键词（使用 jieba 分词）"""
        if not text:
            return []
        words = jieba.lcut(text)
        # 过滤停用词和短词
        valid_words = [w for w in words if w not in self.STOPWORDS and len(w) >= 2 and re.match(r'[\u4e00-\u9fa5]+', w)]
        # 去重并保持顺序
        seen = set()
        result = []
        for w in valid_words:
            if w not in seen:
                seen.add(w)
                result.append(w)
        return result

    def extract_numbers(self, text: str) -> List[str]:
        """提取数字数据（包括百分比）"""
        if not text:
            return []
        return re.findall(r'\d+%?', text)

    def extract_times(self, text: str) -> List[str]:
        """提取时间关键词"""
        if not text:
            return []
        words = jieba.lcut(text)
        return [w for w in words if w in self.TIME_KEYWORDS]

    def extract_emotion(self, text: str) -> str:
        """提取情绪"""
        if not text:
            return '中性'
        words = jieba.lcut(text)
        for w in words:
            if w in self.EMOTION_KEYWORDS:
                return self.EMOTION_KEYWORDS[w]
        return '中性'

    def has_decision_signal(self, text: str) -> bool:
        """判断是否包含决策信号"""
        if not text:
            return False
        words = jieba.lcut(text)
        return any(w in self.DECISION_WORDS for w in words)

    def has_data(self, text: str) -> bool:
        """判断是否包含数据"""
        return bool(re.search(r'\d+', text))

    def should_remember(self, text: str) -> Tuple[bool, float]:
        """
        判断是否应该记住这段内容
        返回: (是否记住, 重要性)
        """
        if not text or len(text.strip()) < 3:
            return False, 0.0

        # 日常废话不记
        if self.is_daily_chat(text):
            return False, 0.0

        # 提取关键词，如果少于2个有效词，不记
        keywords = self.extract_keywords(text)
        if len(keywords) < 2:
            return False, 0.0

        # 计算重要性
        importance = 0.3
        if self.has_decision_signal(text):
            importance = max(importance, 0.8)
        if self.has_data(text):
            importance = max(importance, 0.7)
        if len(keywords) >= 3:
            importance = max(importance, 0.5)

        return True, importance