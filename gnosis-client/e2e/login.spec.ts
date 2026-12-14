import { expect, test } from './fixtures'

test('logging in with valid credentials shows the app shell', async ({
  page,
  user,
}) => {
  await page.goto('/')
  await page.getByLabel('Username').fill(user.username)
  await page.getByLabel('Password').fill(user.password)
  await page.getByRole('button', { name: 'Log In' }).click()

  await expect(page.getByRole('navigation', { name: 'Main' })).toBeVisible()
  await expect(
    page.getByRole('button', { name: `Account menu for ${user.username}` }),
  ).toBeVisible()
  await expect(page.getByRole('button', { name: 'Log In' })).toHaveCount(0)
})

test('wrong credentials show an error and stay on the login page', async ({
  page,
  user,
}) => {
  await page.goto('/')
  await page.getByLabel('Username').fill(user.username)
  await page.getByLabel('Password').fill(`${user.password}-wrong`)
  await page.getByRole('button', { name: 'Log In' }).click()

  await expect(page.getByText('Invalid username or password')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Log In' })).toBeVisible()
  await expect(page.getByRole('navigation', { name: 'Main' })).toHaveCount(0)
})

test('logging out returns to the login page', async ({ loggedInPage }) => {
  await loggedInPage.getByRole('button', { name: /^Account menu for / }).click()
  await loggedInPage.getByRole('menuitem', { name: 'Log out' }).click()

  await expect(loggedInPage.getByRole('button', { name: 'Log In' })).toBeVisible()
  // The session is gone, not just hidden: a reload still shows the login page.
  await loggedInPage.reload()
  await expect(loggedInPage.getByRole('button', { name: 'Log In' })).toBeVisible()
})
