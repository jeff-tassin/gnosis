import { describe, expect, it } from 'vitest'
import { ApiError } from '@/lib/api'
import { isSaveConflict } from './useNotes'

describe('isSaveConflict', () => {
  it('recognises the 409 for a save based on an old version', () => {
    const error = new ApiError(
      409,
      'The note has changed since this version was loaded',
    )
    expect(isSaveConflict(error)).toBe(true)
  })

  it('is not fooled by the duplicate-title 409', () => {
    const error = new ApiError(409, 'A note with this title already exists')
    expect(isSaveConflict(error)).toBe(false)
  })

  it('ignores other failures', () => {
    expect(isSaveConflict(new ApiError(500, 'Failed to save note'))).toBe(false)
    expect(isSaveConflict(new Error('Network down'))).toBe(false)
  })
})
