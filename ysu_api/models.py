"""Pydantic 请求与响应模型。

所有模型继承自 :class:`_BaseModel`，开启 ``from_attributes=True``，
可直接通过 ``Model.model_validate(sdk_dataclass)`` 完成 SDK dataclass
→ Pydantic 的转换。
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class _BaseModel(BaseModel):
    """所有 API 模型的共享基类。"""

    model_config = ConfigDict(from_attributes=True)


# ────────────────────────────────────────────────────────────────────────── #
# CAS / 认证相关模型
# ────────────────────────────────────────────────────────────────────────── #


class CaptchaRequest(_BaseModel):
    """获取验证码请求。"""

    username: str


class CaptchaResponse(_BaseModel):
    """验证码响应。"""

    needed: bool
    image_base64: str | None = None


class Step1Request(_BaseModel):
    """第一重登录请求。"""

    username: str
    password: str
    captcha: str = ""


class Step1Response(_BaseModel):
    """第一重登录响应。

    若 ``needs_mfa=True``，则 ``credential`` 字段包含当前 CAS session 的凭据，
    客户端需在后续 MFA 请求中通过 ``X-CAS-Credential`` Header 回传。
    """

    authenticated: bool
    needs_mfa: bool
    username: str
    credential: str | None = None


class MFARequestCodeRequest(_BaseModel):
    """请求发送 MFA 验证码。"""

    username: str
    method: Literal["sms", "cpdaily"] = "cpdaily"


class MFAChallengeResponse(_BaseModel):
    """MFA 挑战响应。"""

    method: Literal["sms", "cpdaily"]
    method_code: str
    mobile_hint: str
    username: str


class MFASubmitRequest(_BaseModel):
    """提交 MFA 验证码请求。"""

    method: Literal["sms", "cpdaily"]
    method_code: str
    username: str
    code: str


class LoginRequest(_BaseModel):
    """一次性登录请求。"""

    username: str
    password: str
    captcha: str = ""
    mfa_code: str = ""
    mfa_method: Literal["sms", "cpdaily"] = "cpdaily"


class LoginResponse(_BaseModel):
    """登录成功响应。"""

    credential: str


class StatusResponse(_BaseModel):
    """凭据状态检查响应。"""

    authenticated: bool


# ────────────────────────────────────────────────────────────────────────── #
# 教务系统数据模型（与 SDK dataclass 一一对应）
# ────────────────────────────────────────────────────────────────────────── #


class Course(_BaseModel):
    """课程信息。"""

    name: str
    code: str = ""
    teacher: str = ""
    classroom: str = ""
    week_day: int = 0
    start_section: int = 0
    end_section: int = 0
    weeks: str = ""
    credit: str = ""
    course_type: str = ""


class ClassPeriod(_BaseModel):
    """课表节次配置。"""

    name: str = ""
    section: int = 0
    start_time: str = ""
    end_time: str = ""
    is_in_use: bool = False


class TermCalendar(_BaseModel):
    """学期校历配置。"""

    term: str = ""
    start_date: str = ""
    total_weeks: int = 0
    teaching_weeks: int = 0
    is_in_use: bool = False


class CurrentWeek(_BaseModel):
    """指定日期所属的教学周次与星期。"""

    week: int = 0
    weekday: int = 0
    term: str = ""
    date: str = ""


class Exam(_BaseModel):
    """考试安排信息。"""

    name: str
    exam_name: str = ""
    exam_date: str = ""
    exam_time: str = ""
    exam_location: str = ""
    seat_number: str = ""


class Grade(_BaseModel):
    """成绩信息。"""

    course_name: str
    course_code: str = ""
    class_id: str = ""
    score: str = ""
    grade_level: str = ""
    grade_point: str = ""
    credit: str = ""
    hours: str = ""
    term: str = ""
    course_type: str = ""
    course_category: str = ""
    exam_type: str = ""
    study_mode: str = ""
    is_major: bool = False
    is_retake: str = ""
    grade_level_type: str = ""
    department: str = ""
    is_pass: bool = False
    is_valid: bool = True
    special_reason: str = ""
    is_degree_course: bool = False
    project_name: str = ""


class GradeStatistics(_BaseModel):
    """成绩统计信息（最高分 / 最低分 / 平均分）。"""

    scope: str = ""
    term: str = ""
    class_id: str = ""
    course_code: str = ""
    highest_score: float = 0.0
    lowest_score: float = 0.0
    average_score: float = 0.0


class GradeDistribution(_BaseModel):
    """成绩分布信息（按等级分桶的人数）。"""

    scope: str = ""
    term: str = ""
    class_id: str = ""
    course_code: str = ""
    level_code: str = ""
    level_name: str = ""
    count: int = 0


class GradeRanking(_BaseModel):
    """学生成绩排名信息。"""

    scope: str = ""
    term: str = ""
    student_id: str = ""
    class_id: str = ""
    course_code: str = ""
    score: float = 0.0
    rank: int = 0
    total: int = 0
    ranking_type: str = ""


class GPAStats(_BaseModel):
    """学分绩点统计信息。"""

    plan_name: str = ""
    study_type: str = ""
    required_credit_earned: str = ""
    elective_credit_earned: str = ""
    degree_credit_earned: str = ""
    required_credit_failed: str = ""
    gpa_initial: str = ""
    gpa_highest: str = ""
    required_gpa_highest: str = ""
    degree_gpa_initial: str = ""
    degree_gpa_highest: str = ""
    weighted_avg: str = ""
    arithmetic_avg: str = ""
    degree_weighted_avg: str = ""


class StudentInfo(_BaseModel):
    """学生基本信息。"""

    name: str = ""
    name_pinyin: str = ""
    student_id: str = ""
    gender: str = ""
    nation: str = ""
    nationality: str = ""
    department: str = ""
    major: str = ""
    class_name: str = ""
    grade_level: str = ""
    enrollment_date: str = ""
    expected_graduation: str = ""
    education_level: str = ""
    campus: str = ""
    student_status: str = ""
    discipline: str = ""
    study_duration: str = ""
    foreign_language: str = ""


class TrainingPlan(_BaseModel):
    """培养方案课程信息。"""

    course_name: str
    course_code: str = ""
    credit: str = ""
    course_type: str = ""
    required: bool = False
    term: str = ""
    course_group: str = ""


class AcademicWarning(_BaseModel):
    """学业预警信息。"""

    warning_type: str
    warning_level: str = ""
    description: str = ""
    term: str = ""


class AcademicCompletion(_BaseModel):
    """学业完成查询信息。"""

    plan_name: str = ""
    total_required: str = ""
    completed: str = ""
    elective: str = ""
    passed: bool = False


class EvaluationType(_BaseModel):
    """评教类型信息。"""

    name: str
    code: str = ""
    count: int = 0


class EvaluationTask(_BaseModel):
    """待评教任务信息。"""

    wid: str
    wjid: str = ""
    name: str = ""
    course_name: str = ""
    teacher_name: str = ""
    teacher_id: str = ""
    term: str = ""
    term_name: str = ""
    eval_type: str = ""
    eval_type_name: str = ""
    category: str = ""
    category_name: str = ""
    start_time: str = ""
    end_time: str = ""
    sequence: int = 1
    class_name: str = ""
    group_no: str = ""


class QuestionOption(_BaseModel):
    """问卷选项信息。"""

    wid: str
    text: str = ""
    score: float = 0.0
    score_ratio: float = 0.0
    question_id: str = ""


class Question(_BaseModel):
    """问卷题目信息。"""

    tmid: str
    wjid: str = ""
    text: str = ""
    question_type: str = ""
    max_score: float = 0.0
    order: int = 0
    options: list[QuestionOption] = Field(default_factory=list)


class EvaluationDetail(_BaseModel):
    """问卷详情信息。"""

    wjid: str = ""
    name: str = ""
    deadline: str = ""
    questions: list[Question] = Field(default_factory=list)
    teachers: list[dict[str, Any]] = Field(default_factory=list)


class EvaluationAnswer(_BaseModel):
    """单题答案。"""

    tmid: str
    question_type: str = ""
    option_ids: list[str] = Field(default_factory=list)
    text: str = ""


# ────────────────────────────────────────────────────────────────────────── #
# 评教请求模型
# ────────────────────────────────────────────────────────────────────────── #


class CalculateScoreRequest(_BaseModel):
    """计算评教得分请求。"""

    group_no: str
    wjid: str
    eval_type: str
    answers: list[EvaluationAnswer]
    teacher_relation_id: str = ""
    course_name: str = ""
    teacher_name: str = ""
    sequence: int = 1


class SubmitEvaluationRequest(_BaseModel):
    """提交评教请求。"""

    group_no: str
    wjid: str
    eval_type: str
    answers: list[EvaluationAnswer]
    teacher_relation_id: str = ""
    course_name: str = ""
    teacher_name: str = ""
    sequence: int = 1
