import { describe, expect, it } from 'vitest'
import { formatSeconds, stepDurations } from './stepTiming'

const timing = (outlineStartedAt, writeStartedAt = null, finishedAt = null) => ({
  outlineStartedAt,
  writeStartedAt,
  finishedAt,
})

describe('stepDurations：每一步花了多久', () => {
  it('還沒開始：兩步都是 null', () => {
    expect(stepDurations(timing(null), 5000)).toEqual({ outline: null, article: null })
  })

  it('Step 1 進行中：用現在時間算已經過了多久', () => {
    expect(stepDurations(timing(1000), 4000)).toEqual({ outline: 3000, article: null })
  })

  it('Step 2 進行中：Step 1 的時間固定，Step 2 跟著現在時間跑', () => {
    expect(stepDurations(timing(1000, 3000), 8000)).toEqual({ outline: 2000, article: 5000 })
  })

  it('全部完成：之後不管現在幾點，秒數都不會再變', () => {
    expect(stepDurations(timing(1000, 3000, 7000), 99999)).toEqual({ outline: 2000, article: 4000 })
  })

  it('Step 1 就失敗：Step 1 算到失敗為止，Step 2 是 null', () => {
    expect(stepDurations(timing(1000, null, 2500), 99999)).toEqual({ outline: 1500, article: null })
  })

  it('計時器還沒更新（now 比開始時間舊）：不會出現負數', () => {
    expect(stepDurations(timing(5000), 4900)).toEqual({ outline: 0, article: null })
  })
})

describe('formatSeconds', () => {
  it('10 秒以內顯示到小數點一位', () => {
    expect(formatSeconds(1500)).toBe('1.5 秒')
    expect(formatSeconds(0)).toBe('0.0 秒')
  })

  it('10 秒以上顯示整數', () => {
    expect(formatSeconds(17400)).toBe('17 秒')
    expect(formatSeconds(48600)).toBe('49 秒')
  })
})
