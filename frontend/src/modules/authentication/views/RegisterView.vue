<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../store'
import { isAxiosError } from 'axios'
import InputText from '@/shared/ui/components/InputText.vue'
import Button from '@/shared/ui/components/Button.vue'
import Header from '@/shared/ui/components/Header.vue'
import AuthLogo from '../components/AuthLogo.vue'

const auth = useAuthStore()
const router = useRouter()

const email = ref('')
const password = ref('')
const error = ref('')
const emailError = ref('')
const passwordError = ref('')
const loading = ref(false)

function firstMessage(value: unknown): string | undefined {
  if (Array.isArray(value)) return value[0]
  return typeof value === 'string' ? value : undefined
}

async function handleSubmit() {
  error.value = ''
  emailError.value = ''
  passwordError.value = ''
  loading.value = true
  try {
    await auth.register({
      email: email.value,
      password: password.value,
    })
    await router.push({ name: 'track' })
  } catch (err) {
    if (isAxiosError(err)) {
      const data = err.response?.data
      emailError.value = firstMessage(data?.email) ?? ''
      passwordError.value = firstMessage(data?.password) ?? ''
      if (!emailError.value && !passwordError.value) {
        error.value = firstMessage(data?.detail) ?? 'Registration failed'
      }
    } else {
      error.value = 'error: unknown'
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthLogo />
  <Header class="auth-header" heading="Register"></Header>
  <form @submit.prevent="handleSubmit">
    <InputText v-model="email" type="email" label="Email" :error="emailError" required />
    <InputText
      v-model="password"
      type="password"
      label="Password"
      :error="passwordError"
      required
    />
    <Button type="submit" :disabled="loading">Register</Button>
    <p v-if="error">{{ error }}</p>
  </form>

  <p class="login-hint">
    Already have an account?
    <RouterLink :to="{ name: 'login' }">Log in here</RouterLink>
  </p>
</template>

<style scoped>
.auth-header,
form {
  width: 100%;
  max-width: 530px;
  margin-inline: auto;
  box-sizing: border-box;
}

form {
  display: flex;
  flex-direction: column;
  gap: var(--spacing-md);
  padding: var(--padding-app);
}

form > button {
  margin-top: 16px;
}

.login-hint {
  text-align: center;
}
</style>
