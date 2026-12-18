from django.core.cache import cache
from django.db import transaction


def invalidate_course_cache(course_id):
    keys = [f"course:detail:{course_id}"]
    keys += [f"courses:list:limit:{n}" for n in range(1, 101)]
    transaction.on_commit(lambda: cache.delete_many(keys))