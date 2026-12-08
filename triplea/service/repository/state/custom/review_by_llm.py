from triplea.schemas.article import Article
import triplea.service.llm as LLM_fx
from triplea.utils.general import print_error


def short_review_article(article: Article, article_id):
    article.FlagShortReviewByLLM = 1
    try:
        if article.Abstract is None:
            article.Abstract = ""

        r = LLM_fx.question_with_template_for_llm(article.Title, article.Abstract)
        if article.ReviewLLM is None:
            article.ReviewLLM = [r]
        else:
            article.ReviewLLM.append(r)
    except Exception:
        article.FlagShortReviewByLLM = -1
        print_error()

    return article



def short_review_article_with_prompt_fx(
    article: Article,
    article_id,
    prompt_generator_fx,
):
    """
    Review one article using an external prompt generator.

    Behavior:
        LLM success    -> append result to ReviewLLM, Flag = 1
        prompt is None -> no LLM call and no ReviewLLM append, Flag = 1
        exception      -> Flag = -1
    """

    try:
        r = LLM_fx.question_with_prompt_fx_for_llm(
            article_id=article_id,
            prompt_generator_fx=prompt_generator_fx,
        )

        # r is None means prompt_fx deliberately skipped this article.
        if r is None:
            article.FlagShortReviewByLLM = 1
            return article

        # LLM was actually called and produced a packaged result.
        if article.ReviewLLM is None:
            article.ReviewLLM = [r]
        else:
            article.ReviewLLM.append(r)

        # Mark success only AFTER successful processing
        article.FlagShortReviewByLLM = 1

    except Exception:
        article.FlagShortReviewByLLM = -1
        print_error()

    return article