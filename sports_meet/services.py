"""报名和成绩的校验、去重、排名与查询。

学生任务：补全本文件中标注 TODO 的函数，其余代码已提供。
"""
from pandas.conftest import ordered

from .models import Athlete, Event, Issue, Result
from .parsers import is_student_id, parse_result_text


def pick_field(record, names):
    """按顺序返回 record 中第一个存在的字段值。

    值统一转成去掉首尾空白的字符串；字段不存在或值为 None 时返回空字符串。
    """
    for name in names:
        if name in record:
            value = record[name]
            return "" if value is None else str(value).strip()
    return ""


def normalize_record(record):
    """把不同来源的字段名统一成 student_id、event、result 和 source。"""
    return {
        "student_id": pick_field(record, ("学号", "运动员编号")),
        "event": pick_field(record, ("项目", "项目名称")),
        "result": pick_field(record, ("成绩", "比赛成绩")),
        "source": record["source"],
    }


def find_event(events, event_name):
    """按项目名称查找项目对象，找不到时返回 None。"""
    for event in events.values():
        if event.name == event_name:
            return event
    return None


def build_events(rows):
    """把项目设置行转换成 {项目编号: Event}。"""
    events = {}
    for row in rows:
        event = Event.create(row)
        events[event.event_id] = event
    return events


def build_roster(records, events):

    athletes = {}
    issues = []
    for record in records:
        student_id = pick_field(record, ("学号",))
        name = pick_field(record, ("姓名",))
        class_name = pick_field(record, ("班级",))
        gender = pick_field(record, ("性别",))
        event_name = pick_field(record, ("项目",))
        source = record.get("source", "")

        if not is_student_id(student_id):
            issues.append(Issue("报名异常",source,"学号格式错误",student_id,event_name))
            continue

        empty_field = None
        for field_name in ("姓名","班级","性别","项目"):
            if not pick_field(record,(field_name,)):
                empty_field = field_name
                break
        if empty_field:
            issues.append(Issue("报名异常",source,"必填项为空" + empty_field,student_id,event_name))
            continue
        event = find_event(events, event_name)
        if event is None:
            issues.append(Issue("报名异常", source, "项目不存在", student_id, event_name))
            continue
        if gender != event.gender:
            issues.append(Issue("报名异常", source, "性别与项目不符", student_id, event_name))
            continue
        athlete = athletes.get(student_id)
        if athlete is None:
            athlete = Athlete(student_id,name,class_name,gender)
            athletes[student_id] = athlete
        if event.event_id  in athlete.event_ids:
            issues.append(Issue("报名异常", source, "重复报名", student_id, event_name))
            continue
        athlete.event_ids.append(event.event_id)
    return athletes,issues




    """校验报名记录，返回 ({学号: Athlete}, 异常列表)。

    每条记录依次检查：学号格式、必填项、项目是否存在、性别是否相符、是否重复报名。
    任何一项不通过都记录一条「报名异常」并跳过该行。

    提示：用 pick_field() 取值，用 find_event() 按名称找项目。
    运动员第一次出现时创建 Athlete；用 athlete.event_ids 判断是否重复报名。
    """
    #TODO 17
    raise NotImplementedError("TODO 17：build_roster 尚未实现")


def check_record(record, athletes, events):
    student_id = record.get("student_id", "")
    event_name = record.get("event", "")
    result_text = record.get("result", "")
    source = record.get("source", "")

    if not  is_student_id(student_id):
        return Issue("成绩异常",source,"学号格式错误"+ str(student_id),student_id,event_name)

    events = find_event(events,event_name)
    if event_name is None:
        return Issue("成绩异常", source, "项目不存在：" + str(event_name), student_id, event_name)

    if not  str(result_text).strip():
        return  Issue("成绩异常", source, "成绩为空", student_id, event_name)

    try:
        value = parse_result_text(result_text)

    except ValueError as error:
        return  Issue("成绩异常", source, "成绩格式错误：" + str(error), student_id, event_name)

    athlete = athletes.get(student_id)
    if athlete is None or event_name.event_id not  in athlete.event_ids:
        return Issue("成绩异常", source, "未报名：" + str(event_name), student_id, event_name)
    return Result(student_id, event_name.event_id, value, source)
    """校验一条统一字段的成绩记录，返回 Result 或 Issue。

    依次检查学号格式、项目是否存在、成绩能否换算、该运动员是否报名了这个项目。
    不通过时返回 Issue("成绩异常", source, 原因, 学号, 项目)。

    提示：成绩换算用 parse_result_text()，它会抛出 ValueError，用 try/except 捕获。
    判断是否报名：athletes.get(学号) 存在，且项目编号 in athlete.event_ids。
    """
    # TODO 18
    raise NotImplementedError("TODO 18：check_record 尚未实现")


def import_results(records, athletes, events):
    results = []
    issues = []

    accepted = {}
    conflicts = set()
    for record in records:
        normalized = normalize_record(record)
        outcome = check_record(normalized,athletes,events)
        if isinstance(outcome,Issue):
            issues.append(outcome)
            continue
        key = (outcome.student_id,outcome.event_id)

        if key in conflicts:
            issues.append(Issue("冲突",outcome.source,"成绩冲突需要复核",outcome.student_id,outcome.event_id))
            continue
        if key not in accepted:
            accepted[key] = outcome
            results.append(outcome)
            continue

        previous = accepted[key]

        if previous.value == outcome.value:
            issues.append(Issue("重复", outcome.source, "重复成绩，只保留先读到的一条",outcome.student_id, outcome.event_id))
            continue
        results.remove(previous)
        del accepted[key]
        conflicts.add(key)
        issues.append(Issue("冲突", previous.source, "成绩冲突，需要复核",previous.student_id, previous.event_id))

        issues.append(Issue("冲突", outcome.source, "成绩冲突，需要复核",outcome.student_id, outcome.event_id))

    return  results, issues
    """校验并整理成绩记录，返回 (有效成绩列表, 异常列表)。

    同一学号同一项目的记录：成绩相同视为重复，只保留先读到的一条；
    成绩不同视为冲突，该学号该项目的全部记录进入复核，不计入有效成绩。

    提示：先用 normalize_record() 统一字段，再交给 check_record()。
    用字典保存“(学号, 项目编号) → 已接受的成绩”，用集合保存已冲突的键。
    发现冲突时从结果列表中移除已有成绩，并把两条记录都记为「冲突」。
    """
    # TODO 19
    raise NotImplementedError("TODO 19：import_results 尚未实现")


def apply_corrections(results, corrections, events):

    problems = []
    for correction in corrections:
        student_id = correction["student_id"]
        event_name = correction["event"]

        source = f"更正通知 第{correction['line']}行"

        event = find_event(events,event_name)

        target = None
        if event is not None:
            for result in results:
                if result.student_id == student_id and result.event_id == event.event_id:
                    target = result
                    break

        if target is None:
            problems.append(Issue("更正异常",source,"更正对象不存在",student_id,event_name))
            continue
        try:
            old_value = parse_result_text(correction["old"])
            new_value = parse_result_text(correction["new"])

        except ValueError as error:
            problems.append(Issue("更正异常", source, "更正成绩格式错误：" + str(error),student_id, event_name))
            continue
        if target.vale != old_value:
            problems.append(Issue("更正异常", source,f"原成绩不符，当前成绩为 {target.value:g}",student_id, event_name))
            continue
        target.value = new_value
        target.source = target.source + "(已更正)"

    return problems

    """按更正通知修改有效成绩，返回无法更正的异常列表。

    更正对象不存在或原成绩与当前成绩不一致时记录「更正异常」，且不修改成绩。
    修改成功后把来源改成“原来源（已更正）”。

    提示：在 results 中找到学号和项目都相同的那条成绩。
    原成绩和新成绩都用 parse_result_text() 换算。
    """
    # TODO 20
    raise NotImplementedError("TODO 20：apply_corrections 尚未实现")


def rank_event(results, event, points_rule):
    ordered = sorted(results,key=lambda result: result.value, reverse=event.sort_desc())
    record = event.get_record()
    rows = []
    last_value = None
    rank = 0

    for index, result in enumerate(ordered, start=1):
        if last_value is None or result.value != last_value:
            rank = index
            last_value = result.value

        is_record = record is not None and event.is_better(result.value,record)

        rows.append({"学号": result.student_id,"项目": event.name,"成绩": result.value,"名次": rank,"积分": Event.points_for_rank(rank, points_rule),"破纪录": is_record,"来源": result.source,})

    return rows

    """对一个项目的有效成绩排名，返回带名次、积分和破纪录标记的明细行。

    径赛按成绩升序，田赛按成绩降序。成绩并列时名次相同，后面的名次顺延。
    每行包含学号、项目、成绩、名次、积分、破纪录和来源。

    提示：sorted(..., key=lambda result: result.value, reverse=event.sort_desc())。
    遍历时记录上一条成绩：与上一条不同才更新名次，名次等于当前序号。
    积分用 Event.points_for_rank()；破纪录用 event.get_record() 和 event.is_better()。
    """
    # TODO 21
    raise NotImplementedError("TODO 21：rank_event 尚未实现")


def rank_all(results, athletes, events, points_rule):
    """按项目编号依次排名，补充姓名和班级，返回全部明细行。"""
    rows = []
    for event_id in sorted(events):
        event_results = [result for result in results if result.event_id == event_id]
        for row in rank_event(event_results, events[event_id], points_rule):
            athlete = athletes[row["学号"]]
            rows.append({
                "学号": row["学号"],
                "姓名": athlete.name,
                "班级": athlete.class_name,
                **row,
            })
    return rows


def class_points(rows):
    totals = {}
    for row in rows:
        class_name = row["banji"]
        if class_name not in totals:
            totals[class_name] = {"班级": class_name, "积分": 0, "冠军数": 0}
        item = totals[class_name]
        item["jifen"] += row["jifen"]
        if row["mingci"] == 1:
            item["guanjunshu"] += 1
    return sorted(totals.values(),key=lambda item: item["积分"],reverse=True)

    """按班级累计积分和冠军数，返回按积分从高到低排列的字典列表。

    返回的每个字典包含班级、积分、冠军数三个键。

    提示：用字典按班级累计；名次等于 1 时冠军数加 1；
    最后用 sorted(..., key=lambda item: item["积分"], reverse=True)。
    """
    # TODO 22
    raise NotImplementedError("TODO 22：class_points 尚未实现")


def search_rows(rows, keyword):
    text = "" if keyword is None else str(keyword).strip()
    if not text:
        return []
    upper = text.upper()

    found = []
    for row in rows:
        student_id = str(row.get("xuehao","")).upper()
        name = str(row.get("xingming",""))
        if student_id.endswith(upper) or text in name:
            found.append(row)

    return  found

    """按学号后缀或姓名片段查询明细行。关键字为空时返回空列表。

    提示：学号用 str.endswith() 比较，姓名用 in 判断；比较学号前统一转成大写。
    可以用列表推导式。
    """
    # TODO 23
    raise NotImplementedError("TODO 23：search_rows 尚未实现")
