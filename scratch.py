import logging

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)

logger.info("hello info")
logger.debug("hello debug")
logger.warning("hello warning")
logger.error("hello error")
