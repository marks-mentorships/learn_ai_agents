# Glossary

Terms used in this course and its docs. The course runs in the learner's terminal: they write the code, a checker runs it, and they fix it until it passes.

## Courses

**Course**:
One subject taught end to end in its own folder, with its own stages, lessons and exercises.
_Avoid_: Track, module, repo

**Full course**:
A course with lessons, exercises, hints, quizzes and a checker, taken through the course CLI.
_Avoid_: Real course, hands-on course

**Demo course**:
A course with reading lessons only and no exercises or checker. None remain.
_Avoid_: Lite course, preview course

**Stage**:
An ordered group of lessons and exercises inside a course, ending with a quiz.
_Avoid_: Chapter, unit, section

**Lesson**:
A page the learner reads in the browser. It explains one idea and is never graded.
_Avoid_: Article, tutorial

**Exercise**:
A file the learner edits until the checker passes it. The learner cannot move past an exercise until it passes or they skip it.
_Avoid_: Task, assignment, lab

**Original**:
The untouched starting version of an exercise file, restored when the learner resets it.
_Avoid_: Template, scaffold copy, solution

**Checker**:
The code that decides whether an exercise passes, by running tests or querying the tool the exercise targets.
_Avoid_: Grader, validator

**Fixed check**:
The part of an agent exercise's check that runs the learner's code against a fake model, so it gives the same result every time.
_Avoid_: Unit check, offline check

**Live check**:
The part of an agent exercise's check that makes one real model call and asserts only on things the checker can compute itself.
_Avoid_: Integration check, online check

**Catch-up script**:
A script that rebuilds, in a fresh learner account, every object the course expects to exist by the end of a given stage.
_Avoid_: Seed script, restore script

**Course workspace**:
The one shared Snowflake workspace the learner creates in Stage 0 and keeps adding files to through the Snowflake course.
_Avoid_: Course folder, project workspace

## Learners

**Learner**:
The person taking a course.
_Avoid_: Student, user

**Learner account**:
The learner's own account on a paid service (a Snowflake trial, an Anthropic API key) that a course's checker uses for real.
_Avoid_: Shared account, course account
