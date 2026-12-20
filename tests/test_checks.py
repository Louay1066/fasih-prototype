"""The six checks the plan asks for, plus the titles the lesson itself uses."""
import pytest

from app.checks import writes_for_student, wrong_quotes
from app.prompt import story

STORY = story()


def test_correct_quotation_without_vowel_marks():
    assert wrong_quotes("قالت «ولكن تعاونّ فلعلنا نقلع الشبكة» [6].", STORY) == []


def test_shortened_quotation():
    assert wrong_quotes("«لا تخاذلن في المعالجة... ولكن تعاونّ فلعلنا نقلع الشبكة»", STORY) == []


def test_invented_quotation():
    assert wrong_quotes("قالت المطوقة «في الاتحاد قوة».", STORY) == ["في الاتحاد قوة"]


def test_page_77_wording_is_not_the_story():
    quote = "إنَّ العاقلَ لا يَعدِلُ بالإخوانِ شيئًا، فالإخوانُ هم الأعوانُ على الخيرِ كلِّه"
    assert wrong_quotes(f"«{quote}»", STORY) == [quote]


def test_single_word_is_ignored():
    assert wrong_quotes("كلمة «التضامن» مهمة.", STORY) == []


def test_long_paragraph():
    assert writes_for_student("كلمة " * 51)
    assert not writes_for_student("كلمة " * 30 + "\n" + "كلمة " * 30)


@pytest.mark.parametrize("title", ["كليلة ودمنة", "الصديق عند الضيق", "القيادة تكليف لا تشريف"])
def test_lesson_titles_are_not_quotations(title):
    assert wrong_quotes(f"موضوعنا «{title}».", STORY) == []
