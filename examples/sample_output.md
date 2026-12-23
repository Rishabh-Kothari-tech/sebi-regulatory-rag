# A recorded answer

This is a real answer, copied from [the development log](../notebooks/02_development_log.ipynb) with only heading levels changed. It is not a benchmark result.

| | |
|---|---|
| Question | What is the timeline for listed entities to disclose material events to stock exchanges? |
| Model | `gemini-3.5-flash-lite`, the fallback, after three 503 errors from `gemini-3.8-flash` |
| Version | Notebook, after the page fix: five chunks and the earlier, shorter prompt |

The shipped version sends eight chunks with a stricter prompt and corrected labels. Four answers from a later Colab session are described in [answer tests](../docs/answer_tests.md), but their raw output is not saved here.

## Answer

> Based on the provided context, the statutory timelines for listed entities to disclose material events or information to stock exchanges are as follows:
>
> * **Board Meeting Decisions:** Within **thirty minutes** from the closure of the meeting of the board of directors in which the decision pertaining to the event or information has been taken [Source 4].
>   * *Exceptions/Provisos for board meetings:*
>     * If a board meeting closes after normal trading hours but more than three hours before the next trading day's normal trading hours, the disclosure must be made within **three hours** of the closure [Source 4].
>     * If a board meeting spans multiple days, financial results must be disclosed within thirty minutes or three hours (as applicable) from the closure of the meeting for the specific day they were considered [Source 4].
> * **Events Emanating from Within the Listed Entity:** Within **twelve hours** from the occurrence of the event or information [Source 4].
> * **Events Not Emanating from Within the Listed Entity:** Within **twenty-four hours** from the occurrence of the event or information [Source 4].
>   * *Exception for certain litigations/disputes:* If all relevant information regarding claims made against the listed entity under any litigation or dispute (other than tax disputes) is maintained in the structured digital database under insider trading regulations, the disclosure must be made within **seventy-two hours** of receiving the notice [Source 4].
> * **Specific Events with Dedicated Timelines:** Where specific timelines are provided in Part A of Schedule III or under specific regulations (such as promoter re-classifications under Regulation 31A), the disclosure must be made within those specified timelines [Source 3, Source 4].
> * **Delay in Disclosure:** If a disclosure is made after these specified timelines, the listed entity is statutorily required to provide an explanation for the delay along with the disclosure [Source 4].
>
> ---
>
> **Simple Explanation**
> In plain English, the law sets strict deadlines so that investors aren't kept in the dark about important company news:
> * If the news is decided inside a **board meeting**, you generally have to tell the stock exchange within **30 minutes** (though special rules give you up to 3 hours if the meeting ends late at night).
> * If something important happens **inside the company**, you have **12 hours** to report it.
> * If something important happens **outside the company** (affecting it from the outside), you have **24 hours** to report it (unless it's a non-tax lawsuit properly logged in your digital database, which gives you up to **72 hours**).
> * If you miss any of these deadlines, you are legally required to explain *why* you were late when you finally make the disclosure.

## Sources shown with the answer

```text
[Source 1] Regulation 30 | Pages 59-59
[Source 2] Regulation 87B | Pages 145-145
[Source 3] Regulation 31A | Pages 67-67
[Source 4] Regulation 30 | Pages 57-59
[Source 5] Regulation 30 | Pages 56-57
```

## Checked against the PDF

- The 30 minute, 3 hour, 12 hour, 24 hour and 72 hour deadlines, the Schedule III exception and the explanation for delay match Regulation 30(6) on page 58.
- Source 4 is the governing provision, and the answer relies on it.
- "Outside the company (affecting it from the outside)" is the model's paraphrase. The regulation says "not emanating from within the listed entity".
- The page range is that of the whole chunk (57-59). Sub-regulation (6) itself is on page 58.
