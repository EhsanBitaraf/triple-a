import logging
from datetime import datetime
from typing import Optional

from triplea.client.openalex import openalex_by_pmid
from triplea.schemas.article import Article


logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())


def model_openalex_by_pmid(
    article: Article,
    overwrite: bool = False,
) -> Optional[Article]:

    # Validate input type
    if not isinstance(article, Article):
        logger.error(
            "Input 'article' must be an instance of Article; got %r",
            type(article),
        )

        raise ValueError(
            "The 'article' parameter must be an instance of Article."
        )

    # PMID is required for OpenAlex lookup
    if article.PMID is None:
        logger.debug(
            "Article has no PMID, skipping OpenAlex enrichment"
        )
        return None

    try:
        # Ensure EnrichedData is initialized
        if not isinstance(article.EnrichedData, dict):
            article.EnrichedData = {}

        if overwrite:

            logger.debug(
                f"Fetching OpenAlex data for PMID: "
                f"{article.PMID}"
            )

            data = openalex_by_pmid(
                article.PMID
            )

        else:

            if "openalex" in article.EnrichedData:

                logger.debug(
                    f"OpenAlex data already exists "
                    f"for PMID: {article.PMID}, skipping"
                )

                return None

            logger.debug(
                f"Fetching OpenAlex data for PMID: "
                f"{article.PMID}"
            )

            data = openalex_by_pmid(
                article.PMID
            )

        # No OpenAlex result
        if data is None:

            logger.warning(
                f"No OpenAlex data found "
                f"for PMID: {article.PMID}"
            )

            return None

        # Existing OpenAlex enrichment
        if "openalex" in article.EnrichedData:

            if overwrite:

                logger.info(
                    f"Overwriting existing OpenAlex data "
                    f"for PMID: {article.PMID}"
                )

                article.EnrichedData["openalex"] = {
                    "date": datetime.now(),
                    "data": data,
                }

                return article

            logger.debug(
                f"OpenAlex data already exists "
                f"for PMID: {article.PMID}, skipping"
            )

            return None

        # First OpenAlex enrichment
        logger.info(
            f"Adding OpenAlex data "
            f"for PMID: {article.PMID}"
        )

        article.EnrichedData["openalex"] = {
            "date": datetime.now(),
            "data": data,
        }

        return article

    except Exception as e:

        logger.error(
            f"Error fetching OpenAlex data "
            f"for PMID {article.PMID}: {str(e)}"
        )

        raise