<template>
  <div class="register-container">
    <div class="register-card">
      <div class="register-header">
        <el-icon size="48" color="#67c23a"><UserPlus /></el-icon>
        <h1 class="logo-text">加入社区拼鲜</h1>
        <p class="subtitle">开启省钱、环保的美食之旅</p>
      </div>
      
      <el-form
        ref="registerFormRef"
        :model="registerForm"
        :rules="registerRules"
        class="register-form"
        label-position="top"
      >
        <el-form-item label="手机号" prop="phone">
          <el-input
            v-model="registerForm.phone"
            placeholder="请输入手机号"
            prefix-icon="User"
            size="large"
          />
        </el-form-item>
        
        <el-form-item label="昵称" prop="nickname">
          <el-input
            v-model="registerForm.nickname"
            placeholder="请输入昵称（选填）"
            prefix-icon="EditPen"
            size="large"
          />
        </el-form-item>
        
        <el-form-item label="密码" prop="password">
          <el-input
            v-model="registerForm.password"
            type="password"
            placeholder="请输入密码（至少6位）"
            prefix-icon="Lock"
            size="large"
            show-password
          />
        </el-form-item>
        
        <el-form-item label="确认密码" prop="confirmPassword">
          <el-input
            v-model="registerForm.confirmPassword"
            type="password"
            placeholder="请再次输入密码"
            prefix-icon="Lock"
            size="large"
            show-password
          />
        </el-form-item>
        
        <el-form-item label="地址" prop="address">
          <el-input
            v-model="registerForm.address"
            type="textarea"
            placeholder="请输入您的地址（选填，用于定位附近商家）"
            :rows="2"
          />
          <div class="location-tip">
            <el-button type="text" @click="getLocation">
              <el-icon><Location /></el-icon>
              自动获取位置
            </el-button>
          </div>
        </el-form-item>
        
        <el-form-item>
          <el-checkbox v-model="registerForm.isVolunteer">
            我愿意成为志愿者，参与临期食援配送获取积分
          </el-checkbox>
        </el-form-item>
        
        <el-form-item>
          <el-checkbox v-model="registerForm.agreeTerms">
            我已阅读并同意
            <a href="#" class="term-link">《用户协议》</a>
            和
            <a href="#" class="term-link">《隐私政策》</a>
          </el-checkbox>
        </el-form-item>
        
        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            class="register-button"
            @click="handleRegister"
          >
            立即注册
          </el-button>
        </el-form-item>
      </el-form>
      
      <div class="register-footer">
        <span>已有账号？</span>
        <router-link to="/login" class="login-link">立即登录</router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import { useUserStore } from '@/stores/user'
import amapApi from '@/api/amap'

const router = useRouter()
const userStore = useUserStore()

const registerFormRef = ref<FormInstance>()
const loading = ref(false)

const registerForm = reactive({
  phone: '',
  nickname: '',
  password: '',
  confirmPassword: '',
  address: '',
  latitude: null,
  longitude: null,
  isVolunteer: false,
  agreeTerms: false
})

const validateConfirmPassword = (rule: any, value: string, callback: any) => {
  if (value !== registerForm.password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const validateAgreeTerms = (rule: any, value: boolean, callback: any) => {
  if (!value) {
    callback(new Error('请阅读并同意用户协议'))
  } else {
    callback()
  }
}

const registerRules: FormRules = {
  phone: [
    { required: true, message: '请输入手机号', trigger: 'blur' },
    { pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    { validator: validateConfirmPassword, trigger: 'blur' }
  ],
  agreeTerms: [
    { validator: validateAgreeTerms, trigger: 'change' }
  ]
}

const getLocation = () => {
  if ('geolocation' in navigator) {
    navigator.geolocation.getCurrentPosition(
      async (position) => {
        registerForm.latitude = position.coords.latitude
        registerForm.longitude = position.coords.longitude
        
        try {
          const response = await amapApi.reverseGeocode(
            position.coords.latitude,
            position.coords.longitude
          )
          registerForm.address = response.data.data.formatted_address
          ElMessage.success('位置获取成功')
        } catch (error) {
          ElMessage.warning('位置获取成功，但地址解析失败')
        }
      },
      (error) => {
        ElMessage.error('位置获取失败：' + error.message)
      },
      { enableHighAccuracy: true }
    )
  } else {
    ElMessage.warning('您的浏览器不支持地理位置功能')
  }
}

const handleRegister = async () => {
  if (!registerFormRef.value) return
  
  await registerFormRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        const registerData = {
          phone: registerForm.phone,
          password: registerForm.password,
          nickname: registerForm.nickname || undefined,
          address: registerForm.address || undefined,
          latitude: registerForm.latitude,
          longitude: registerForm.longitude,
          is_volunteer: registerForm.isVolunteer
        }
        
        await userStore.register(registerData)
        ElMessage.success('注册成功')
        router.push('/')
      } catch (error) {
        console.error('Register error:', error)
      } finally {
        loading.value = false
      }
    }
  })
}
</script>

<style lang="scss" scoped>
.register-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 40px 0;
}

.register-card {
  width: 480px;
  padding: 40px;
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
}

.register-header {
  text-align: center;
  margin-bottom: 32px;

  .logo-text {
    font-size: 24px;
    font-weight: bold;
    color: #67c23a;
    margin: 12px 0 8px 0;
  }

  .subtitle {
    color: #909399;
    font-size: 14px;
  }
}

.register-form {
  :deep(.el-form-item__label) {
    font-weight: 500;
  }

  .register-button {
    width: 100%;
    height: 48px;
    font-size: 16px;
    background: linear-gradient(135deg, #67c23a 0%, #85ce61 100%);
    border: none;
  }

  .location-tip {
    margin-top: 8px;

    .el-button {
      padding: 0;
      color: #67c23a;
    }
  }

  .term-link {
    color: #409eff;
    text-decoration: none;

    &:hover {
      text-decoration: underline;
    }
  }
}

.register-footer {
  text-align: center;
  margin-top: 24px;
  color: #909399;
  font-size: 14px;

  .login-link {
    color: #67c23a;
    text-decoration: none;
    margin-left: 8px;
    font-weight: 500;

    &:hover {
      text-decoration: underline;
    }
  }
}
</style>
