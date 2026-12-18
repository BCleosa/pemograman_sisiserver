from django.core.cache import cache
from django.db import transaction


def _delete_on_commit(keys):
    transaction.on_commit(lambda: cache.delete_many(keys))


def invalidate_course_cache(course_id):
    keys = [
        f"course:detail:{course_id}",
        f"course:lessons:{course_id}",
        f"course:assignments:{course_id}",
    ]
    keys += [f"courses:list:limit:{n}" for n in range(1, 101)]
    _delete_on_commit(keys)


def invalidate_lessons_cache(*course_ids):
    _delete_on_commit([f"course:lessons:{i}" for i in course_ids])


def invalidate_assignments_cache(*course_ids):
    _delete_on_commit([f"course:assignments:{i}" for i in course_ids])