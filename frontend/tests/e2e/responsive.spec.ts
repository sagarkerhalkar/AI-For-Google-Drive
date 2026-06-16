import { expect, test } from '@playwright/test'

test('login experience is visible and usable', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: /Drive knowledge, governed beautifully/i })).toBeVisible()
  await expect(page.getByLabel('Email')).toBeVisible()
  await expect(page.getByLabel('Password')).toBeVisible()
  await expect(page.getByRole('button', { name: /sign in/i })).toBeVisible()
})

test('layout does not overflow the viewport', async ({ page }) => {
  await page.goto('/')
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
  expect(overflow).toBeLessThanOrEqual(1)
})

test('reduced motion preference remains usable', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/')
  await expect(page.getByRole('button', { name: /sign in/i })).toBeEnabled()
})
