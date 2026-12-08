
import click
from triplea.config.settings import SETTINGS
from triplea.schemas.article import Article
import triplea.service.repository.persist as persist
import triplea.service.repository.state as state_manager
from triplea.service.click_logger import logger
from triplea.utils.general import print_error
from triplea.utils.general import get_tqdm



def go_article_review_by_llm_with_prompt_fx(
    prompt_generator_fx,
    proccess_bar=True,
):
    """
    Sequentially process articles whose FlagShortReviewByLLM == 0,
    using an externally supplied prompt generator function.

    The processing model intentionally follows go_article_review_by_llm:
        - select FlagShortReviewByLLM == 0
        - process articles one by one
        - persist each article immediately
        - periodically refresh persistence
    """

    max_refresh_point = SETTINGS.AAA_CLI_ALERT_POINT

    l_id = persist.get_article_id_list_by_cstate(
        0,
        "FlagShortReviewByLLM",
    )

    total_article_in_current_state = len(l_id)

    logger.DEBUG(
        f"{total_article_in_current_state} Article(s) "
        "is in FlagShortReviewByLLM 0"
    )

    if proccess_bar:
        bar = click.progressbar(
            length=len(l_id),
            show_pos=True,
            show_percent=True,
        )

    refresh_point = 0
    n = 0

    for id in l_id:

        current_state = None
        a = None
        updated_article = None

        try:
            n += 1

            # Same periodic persistence refresh concept
            # used by go_article_review_by_llm().
            if refresh_point >= max_refresh_point:
                refresh_point = 0
                persist.refresh()

                if proccess_bar:
                    print()
                    logger.INFO(
                        f"There are "
                        f"{total_article_in_current_state - n} "
                        "article(s) left",
                        forecolore="yellow",
                    )
            else:
                refresh_point += 1

            # -----------------------------
            # Load article
            # -----------------------------
            a = persist.get_article_by_id(id)

            try:
                updated_article = Article(**a.copy())
            except Exception:
                print()
                logger.ERROR(
                    f"Error in parsing article. ID = {id}"
                )
                raise Exception("Article Not Parsed.")

            # -----------------------------
            # Get current flag
            # -----------------------------
            try:
                current_state = updated_article.FlagShortReviewByLLM
            except Exception:
                current_state = 0

            # -----------------------------
            # Progress
            # -----------------------------
            if proccess_bar:
                bar.label = (
                    f"Article {id}, Review By LLM "
                    "with custom prompt."
                )
                bar.update(1)

            # -----------------------------
            # Process
            # -----------------------------
            if current_state is None:
                updated_article = (
                    state_manager.short_review_article_with_prompt_fx(
                        updated_article,
                        id,
                        prompt_generator_fx,
                    )
                )

            elif current_state == -1:
                updated_article = (
                    state_manager.short_review_article_with_prompt_fx(
                        updated_article,
                        id,
                        prompt_generator_fx,
                    )
                )

            elif current_state == 0:
                updated_article = (
                    state_manager.short_review_article_with_prompt_fx(
                        updated_article,
                        id,
                        prompt_generator_fx,
                    )
                )

            elif current_state == 1:
                pass

            else:
                raise NotImplementedError(
                    f"Unknown FlagShortReviewByLLM state: "
                    f"{current_state}"
                )

            # Persist immediately after this article
            persist.update_article_by_id(
                updated_article,
                id,
            )

        except Exception:
            # Similar defensive behavior to original
            # go_article_review_by_llm().
            try:
                if (
                    a is not None
                    and (
                        current_state == 0
                        or current_state is None
                    )
                ):
                    failed_article = Article(**a.copy())
                    failed_article.FlagShortReviewByLLM = -1

                    persist.update_article_by_id(
                        failed_article,
                        id,
                    )

            except Exception:
                pass

            persist.refresh()
            print_error()

    persist.refresh()

def go_article_review_by_llm(proccess_bar=True):
    max_refresh_point = SETTINGS.AAA_CLI_ALERT_POINT
    l_id = persist.get_article_id_list_by_cstate(0, "FlagShortReviewByLLM")
    total_article_in_current_state = len(l_id)
    n = 0
    logger.DEBUG(
        f"""{str(
        len(l_id))} Article(s) is in FlagShortReviewByLLM {str(0)}"""
    )

    if proccess_bar:
        bar = click.progressbar(length=len(l_id), show_pos=True, show_percent=True)

    refresh_point = 0

    for id in l_id:
        try:

            # # --------------Stop fromfile------------------
            # # Expire and Change with new LLM Json Template
            # f = open("stop.json")
            # stop_data = json.load(f)
            # if stop_data["Stop"] == 1:
            #     print()
            #     logger.INFO("Exit from StopData.")
            #     return
            # # --------------Stop fromfile------------------

            n = n + 1
            current_state = None
            if refresh_point == max_refresh_point:
                refresh_point = 0
                persist.refresh()
                if proccess_bar:
                    print()
                    logger.INFO(
                        f"There are {str(total_article_in_current_state - n)} article(s) left ",  # noqa: E501
                        forecolore="yellow",
                    )
                if proccess_bar is False:
                    bar.label = f"There are {str(total_article_in_current_state - n)} article(s) left "  # noqa: E501
                    bar.update(max_refresh_point)
            else:
                refresh_point = refresh_point + 1

            a = persist.get_article_by_id(id)
            try:
                updated_article = Article(**a.copy())
            except Exception:
                print()
                print(logger.ERROR(f"Error in parsing article. ID = {id}"))
                raise Exception("Article Not Parsed.")
            try:
                current_state = updated_article.FlagShortReviewByLLM  # -------
            except Exception:
                current_state = 0

            if proccess_bar:
                bar.label = f"""Article {id}, Review By LLM."""
                bar.update(1)

            if current_state is None:
                updated_article = state_manager.short_review_article(
                    updated_article, id
                )
            elif current_state == -1:
                updated_article = state_manager.short_review_article(
                    updated_article, id
                )
            elif current_state == 0:
                updated_article = state_manager.short_review_article(
                    updated_article, id
                )
            elif current_state == 1:
                pass

            else:
                raise NotImplementedError

            persist.update_article_by_id(updated_article, id)

        except Exception:
            if current_state == 0 or current_state is None:
                updated_article = Article(**a.copy())
                updated_article.FlagShortReviewByLLM = -1  # ------------------
                persist.update_article_by_id(updated_article, id)
                persist.refresh()
                print_error()

            else:
                persist.refresh()
                print_error()
    persist.refresh()

