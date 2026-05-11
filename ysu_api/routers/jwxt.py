"""教务系统查询与评教路由。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from ysu_sdk.jwxt.client import JWXTClient
from ysu_sdk.jwxt.types import EvaluationAnswer as _SDKEvaluationAnswer

from ysu_api.deps import get_jwxt_client
from ysu_api.models import (
    AcademicCompletion,
    AcademicWarning,
    CalculateScoreRequest,
    ClassPeriod,
    Course,
    CurrentWeek,
    EvaluationAnswer,
    EvaluationDetail,
    EvaluationTask,
    EvaluationType,
    Exam,
    GPAStats,
    Grade,
    GradeDistribution,
    GradeRanking,
    GradeStatistics,
    StudentInfo,
    SubmitEvaluationRequest,
    TermCalendar,
    TrainingPlan,
)

router = APIRouter(prefix="/jwxt", tags=["jwxt"])


def _to_sdk_answers(answers: list[EvaluationAnswer]) -> list[_SDKEvaluationAnswer]:
    """评教请求体的答案列表 → SDK 数据类。"""
    return [
        _SDKEvaluationAnswer(
            tmid=a.tmid,
            question_type=a.question_type,
            option_ids=a.option_ids,
            text=a.text,
        )
        for a in answers
    ]


# ────────────────────────────────────────────────────────────────────────── #
# 学生基本信息
# ────────────────────────────────────────────────────────────────────────── #


@router.get("/student/info", response_model=StudentInfo)
def query_student_info(
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> StudentInfo:
    """查询当前登录学生的基本信息。"""
    return StudentInfo.model_validate(jwxt.query_student_info())


# ────────────────────────────────────────────────────────────────────────── #
# 成绩查询
# ────────────────────────────────────────────────────────────────────────── #


@router.get("/grades", response_model=list[Grade])
def query_grades(
    term: str | None = Query(None, description="学年学期，如 2025-2026-1"),
    course_name: str | None = Query(None, description="按课程名模糊匹配"),
    page_size: int = Query(100, ge=1, le=500),
    page_number: int = Query(1, ge=1),
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> list[Grade]:
    """查询学生成绩。"""
    rows = jwxt.query_grades(
        term=term,
        course_name=course_name,
        page_size=page_size,
        page_number=page_number,
    )
    return [Grade.model_validate(g) for g in rows]


@router.get("/gpa", response_model=GPAStats)
def query_gpa_stats(
    student_id: str | None = Query(None, description="学号；留空则自动查询当前学生"),
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> GPAStats:
    """查询学分绩点统计。"""
    return GPAStats.model_validate(jwxt.query_gpa_stats(student_id=student_id))


@router.get("/grades/statistics", response_model=GradeStatistics)
def query_grade_statistics(
    class_id: str | None = Query(None, description="教学班ID（JXBID）；与 course_code 二选一"),
    course_code: str | None = Query(None, description="课程号（KCH）；与 class_id 二选一"),
    term: str | None = Query(None, description="学年学期；留空则查询当前学期"),
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> GradeStatistics:
    """查询成绩统计（最高分 / 最低分 / 平均分）。

    ``class_id`` 与 ``course_code`` 必须仅提供其一：

    - 仅 ``class_id``：按教学班统计；
    - 仅 ``course_code``：按课程总体统计（聚合所有教学班）。
    """
    result = jwxt.query_grade_statistics(
        term=term, class_id=class_id, course_code=course_code
    )
    return GradeStatistics.model_validate(result)


@router.get("/grades/distribution", response_model=list[GradeDistribution])
def query_grade_distribution(
    class_id: str | None = Query(None, description="教学班ID（JXBID）；与 course_code 二选一"),
    course_code: str | None = Query(None, description="课程号（KCH）；与 class_id 二选一"),
    term: str | None = Query(None, description="学年学期；留空则查询当前学期"),
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> list[GradeDistribution]:
    """查询成绩分布（按等级分桶的人数）。

    ``class_id`` 与 ``course_code`` 必须仅提供其一。
    """
    rows = jwxt.query_grade_distribution(
        term=term, class_id=class_id, course_code=course_code
    )
    return [GradeDistribution.model_validate(d) for d in rows]


@router.get("/grades/ranking", response_model=GradeRanking)
def query_grade_ranking(
    class_id: str | None = Query(None, description="教学班ID（JXBID）；与 course_code 二选一"),
    course_code: str | None = Query(None, description="课程号（KCH）；与 class_id 二选一"),
    term: str | None = Query(None, description="学年学期；留空则查询当前学期"),
    student_id: str | None = Query(None, description="学号；留空则查询当前登录学生"),
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> GradeRanking:
    """查询学生成绩排名。

    ``class_id`` 与 ``course_code`` 必须仅提供其一：

    - 仅 ``class_id``：教学班内排名；
    - 仅 ``course_code``：课程总体排名（聚合所有教学班）。
    """
    result = jwxt.query_grade_ranking(
        term=term,
        student_id=student_id,
        class_id=class_id,
        course_code=course_code,
    )
    return GradeRanking.model_validate(result)


# ────────────────────────────────────────────────────────────────────────── #
# 课表查询
# ────────────────────────────────────────────────────────────────────────── #


@router.get("/schedule", response_model=list[Course])
def query_schedule(
    term: str | None = Query(None, description="学年学期；留空则查询当前学期"),
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> list[Course]:
    """查询学生整学期课表。"""
    return [Course.model_validate(c) for c in jwxt.query_schedule(term=term)]


@router.get("/schedule/experimental", response_model=list[Course])
def query_schedule_experimental(
    term: str | None = Query(None, description="学年学期；留空则查询当前学期"),
    course_category: str = Query("all", description="课表类别：all / theory / experiment"),
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> list[Course]:
    """查询学生课表（实验选课结果）。"""
    rows = jwxt.query_schedule_experimental(
        term=term,
        course_category=course_category,
    )
    return [Course.model_validate(c) for c in rows]


@router.get("/schedule/unscheduled", response_model=list[Course])
def query_unscheduled_courses(
    term: str | None = Query(None, description="学年学期；留空则查询当前学期"),
    course_category: str = Query("all", description="课表类别：all / theory / experiment"),
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> list[Course]:
    """查询学生理论/实验未排课列表。"""
    rows = jwxt.query_unscheduled_courses(
        term=term,
        course_category=course_category,
    )
    return [Course.model_validate(c) for c in rows]


@router.get("/class-periods", response_model=list[ClassPeriod])
def query_class_periods(
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> list[ClassPeriod]:
    """查询课表节次配置（每节课的起止时间）。"""
    return [ClassPeriod.model_validate(p) for p in jwxt.query_class_periods()]


@router.get("/term-calendar", response_model=TermCalendar)
def query_term_calendar(
    term: str | None = Query(None, description="学年学期；留空则查询当前学期"),
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> TermCalendar:
    """查询学期校历配置。"""
    return TermCalendar.model_validate(jwxt.query_term_calendar(term=term))


@router.get("/current-week", response_model=CurrentWeek)
def query_current_week(
    term: str | None = Query(None, description="学年学期；留空则查询当前学期"),
    date: str | None = Query(None, description="日期 YYYY-MM-DD；留空则使用今天"),
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> CurrentWeek:
    """查询指定日期所属的教学周次与星期。"""
    return CurrentWeek.model_validate(jwxt.query_current_week(term=term, date=date))


# ────────────────────────────────────────────────────────────────────────── #
# 考试安排
# ────────────────────────────────────────────────────────────────────────── #


@router.get("/exams", response_model=list[Exam])
def query_exams(
    term: str | None = Query(None, description="学年学期；留空则查询当前学期"),
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> list[Exam]:
    """查询我的考试安排。"""
    return [Exam.model_validate(e) for e in jwxt.query_exams(term=term)]


# ────────────────────────────────────────────────────────────────────────── #
# 培养方案 / 学业完成 / 学业预警
# ────────────────────────────────────────────────────────────────────────── #


@router.get("/training-plan", response_model=list[TrainingPlan])
def query_training_plan(
    page_size: int = Query(500, ge=1, le=1000),
    page_number: int = Query(1, ge=1),
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> list[TrainingPlan]:
    """查询个人培养方案课程列表。"""
    rows = jwxt.query_training_plan(
        page_size=page_size,
        page_number=page_number,
    )
    return [TrainingPlan.model_validate(t) for t in rows]


@router.get("/academic-completion", response_model=AcademicCompletion)
def query_academic_completion(
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> AcademicCompletion:
    """查询学业完成情况。"""
    return AcademicCompletion.model_validate(jwxt.query_academic_completion())


@router.get("/academic-warnings", response_model=list[AcademicWarning])
def query_academic_warnings(
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> list[AcademicWarning]:
    """查询学业预警结果。"""
    return [AcademicWarning.model_validate(w) for w in jwxt.query_academic_warnings()]


# ────────────────────────────────────────────────────────────────────────── #
# 评教
# ────────────────────────────────────────────────────────────────────────── #


@router.get("/evaluation/types", response_model=list[EvaluationType])
def query_evaluation_types(
    term: str | None = Query(None, description="学年学期；留空则查询当前学期"),
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> list[EvaluationType]:
    """查询评教类型及待评数量。"""
    return [EvaluationType.model_validate(t) for t in jwxt.query_evaluation_types(term=term)]


@router.get("/evaluation/pending", response_model=list[EvaluationTask])
def query_pending_evaluations(
    eval_type: str = Query(..., description="评教类型代码，如 01（学生评教）或 07（随堂调查）"),
    term: str | None = Query(None, description="学年学期；留空则查询当前学期"),
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> list[EvaluationTask]:
    """查询指定类型的待评教任务列表。"""
    rows = jwxt.query_pending_evaluations(
        eval_type=eval_type,
        term=term,
    )
    return [EvaluationTask.model_validate(t) for t in rows]


@router.get("/evaluation/detail", response_model=EvaluationDetail)
def get_evaluation_detail(
    group_no: str = Query(..., description="分组标识 GROUPNO"),
    eval_type: str = Query(..., description="评教类型代码"),
    sequence: int = Query(1, ge=1, description="评教次序"),
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> EvaluationDetail:
    """获取评教问卷详情。"""
    detail = jwxt.get_evaluation_detail(
        group_no=group_no,
        eval_type=eval_type,
        sequence=sequence,
    )
    return EvaluationDetail.model_validate(detail)


@router.post("/evaluation/calculate-score")
def calculate_evaluation_score(
    payload: CalculateScoreRequest,
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> dict[str, Any]:
    """计算评教答案得分（预检）。

    在正式提交前调用，可验证答案格式并获取预估得分。
    """
    return jwxt.calculate_evaluation_score(
        group_no=payload.group_no,
        wjid=payload.wjid,
        eval_type=payload.eval_type,
        answers=_to_sdk_answers(payload.answers),
        teacher_relation_id=payload.teacher_relation_id,
        course_name=payload.course_name,
        teacher_name=payload.teacher_name,
        sequence=payload.sequence,
    )


@router.post("/evaluation/submit")
def submit_evaluation(
    payload: SubmitEvaluationRequest,
    jwxt: JWXTClient = Depends(get_jwxt_client),
) -> dict[str, str]:
    """提交评教答案。

    这是唯一的写操作，提交后不可修改。
    """
    jwxt.submit_evaluation(
        group_no=payload.group_no,
        wjid=payload.wjid,
        eval_type=payload.eval_type,
        answers=_to_sdk_answers(payload.answers),
        teacher_relation_id=payload.teacher_relation_id,
        course_name=payload.course_name,
        teacher_name=payload.teacher_name,
        sequence=payload.sequence,
    )
    return {"detail": "evaluation submitted successfully"}
