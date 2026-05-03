<template>
  <div class="group-buy-list">
    <el-card class="page-container">
      <div class="page-title">
        <el-icon size="24" color="#67c23a"><User /></el-icon>
        社区拼单
      </div>
      
      <div class="filter-section">
        <el-select v-model="filter.status" placeholder="状态筛选" clearable @change="loadData">
          <el-option label="拼单中" value="pending" />
          <el-option label="已成团" value="confirmed" />
          <el-option label="已取消" value="cancelled" />
        </el-select>
        
        <el-button type="primary" @click="$router.push('/group-buy/create')">
          <el-icon><Plus /></el-icon>
          发起拼单
        </el-button>
      </div>
      
      <el-empty v-if="loading && groupBuys.length === 0" description="加载中..." />
      
      <el-empty v-if="!loading && groupBuys.length === 0" description="暂无拼单">
        <template #image>
          <el-icon size="48" color="#c0c4cc"><User /></el-icon>
        </template>
        <el-button type="primary" @click="$router.push('/group-buy/create')">
          发起第一个拼单
        </el-button>
      </el-empty>
      
      <div v-if="groupBuys.length > 0" class="group-buy-list-container">
        <div
          v-for="groupBuy in groupBuys"
          :key="groupBuy._id"
          class="group-buy-item card-hover"
          @click="$router.push(`/group-buy/${groupBuy._id}`)"
        >
          <div class="item-header">
            <div class="merchant-info">
              <el-avatar :size="48">
                <el-icon><Shop /></el-icon>
              </el-avatar>
              <div class="merchant-detail">
                <div class="merchant-name">{{ groupBuy.merchant_name }}</div>
                <div class="location">
                  <el-icon><Location /></el-icon>
                  {{ groupBuy.pickup_location }}
                </div>
              </div>
            </div>
            <el-tag :type="getStatusType(groupBuy.status)" size="large">
              {{ getStatusText(groupBuy.status) }}
            </el-tag>
          </div>
          
          <div class="dishes-section">
            <div class="dishes-title">拼单套餐</div>
            <div class="dishes-list">
              <span v-for="(dish, index) in groupBuy.dishes" :key="index" class="dish-tag">
                {{ dish.name }}
              </span>
            </div>
          </div>
          
          <div class="info-section">
            <div class="price-info">
              <div class="current-price">
                <span class="symbol">¥</span>
                <span class="value">{{ groupBuy.discounted_price }}</span>
              </div>
              <div class="original-price">
                原价 ¥{{ groupBuy.total_price }}
              </div>
              <div class="discount-badge">
                {{ (groupBuy.discount_rate * 100).toFixed(0) }}折
              </div>
            </div>
            
            <div class="progress-info">
              <div class="progress-text">
                <span class="current">{{ groupBuy.current_members }}</span>
                <span class="separator">/</span>
                <span class="min">{{ groupBuy.min_members }}人成团</span>
              </div>
              <el-progress
                :percentage="(groupBuy.current_members / groupBuy.min_members) * 100"
                :status="getProgressStatus(groupBuy)"
                :stroke-width="10"
              />
            </div>
            
            <div class="time-info">
              <el-icon><Timer /></el-icon>
              <span>截止时间：{{ formatTime(groupBuy.expires_at) }}</span>
            </div>
          </div>
          
          <div class="action-section">
            <el-button type="primary" :disabled="groupBuy.status !== 'pending'">
              {{ groupBuy.status === 'pending' ? '立即参加' : '拼单已结束' }}
            </el-button>
            <el-button v-if="groupBuy.creator_id === currentUserId" type="danger" text>
              我的拼单
            </el-button>
          </div>
        </div>
      </div>
      
      <div v-if="pagination.total > 0" class="pagination-section">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.page_size"
          :page-sizes="[10, 20, 50]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadData"
          @current-change="loadData"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useUserStore } from '@/stores/user'
import groupBuyApi from '@/api/groupBuy'
import amapApi from '@/api/amap'
import dayjs from 'dayjs'

const userStore = useUserStore()
const currentUserId = computed(() => userStore.user?._id)

const loading = ref(false)
const groupBuys = ref([])
const currentLocation = reactive({ latitude: 39.9042, longitude: 116.4074 })

const filter = reactive({
  status: 'pending'
})

const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

const getStatusType = (status) => {
  const types = {
    pending: 'warning',
    confirmed: 'success',
    cancelled: 'info',
    completed: 'primary'
  }
  return types[status] || 'info'
}

const getStatusText = (status) => {
  const texts = {
    pending: '拼单中',
    confirmed: '已成团',
    cancelled: '已取消',
    completed: '已完成'
  }
  return texts[status] || status
}

const getProgressStatus = (groupBuy) => {
  const ratio = groupBuy.current_members / groupBuy.min_members
  if (ratio >= 1) return 'success'
  if (ratio >= 0.6) return ''
  return 'exception'
}

const formatTime = (time) => {
  return dayjs(time).format('MM-DD HH:mm')
}

const getLocation = () => {
  if ('geolocation' in navigator) {
    navigator.geolocation.getCurrentPosition(
      (position) => {
        currentLocation.latitude = position.coords.latitude
        currentLocation.longitude = position.coords.longitude
        loadData()
      },
      (error) => {
        console.error('Location error:', error)
        loadData()
      }
    )
  } else {
    loadData()
  }
}

const loadData = async () => {
  loading.value = true
  try {
    const params = {
      latitude: currentLocation.latitude,
      longitude: currentLocation.longitude,
      status: filter.status,
      page: pagination.page,
      page_size: pagination.page_size
    }
    
    const response = await groupBuyApi.getNearby(params)
    const data = response.data.data
    groupBuys.value = data.group_buys || []
    pagination.total = data.pagination?.total || 0
  } catch (error) {
    console.error('Load group buys error:', error)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  getLocation()
})
</script>

<style lang="scss" scoped>
.group-buy-list {
  .filter-section {
    display: flex;
    justify-content: space-between;
    margin-bottom: 20px;
  }
  
  .group-buy-list-container {
    display: flex;
    flex-direction: column;
    gap: 16px;
  }
  
  .group-buy-item {
    padding: 20px;
    border-radius: 12px;
    background: #fff;
    border: 1px solid #ebeef5;
    
    .item-header {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      margin-bottom: 16px;
      
      .merchant-info {
        display: flex;
        gap: 12px;
        
        .merchant-detail {
          .merchant-name {
            font-size: 16px;
            font-weight: bold;
            color: #303133;
            margin-bottom: 4px;
          }
          
          .location {
            display: flex;
            align-items: center;
            gap: 4px;
            font-size: 13px;
            color: #909399;
          }
        }
      }
    }
    
    .dishes-section {
      margin-bottom: 16px;
      
      .dishes-title {
        font-size: 13px;
        color: #909399;
        margin-bottom: 8px;
      }
      
      .dishes-list {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        
        .dish-tag {
          background: #f5f7fa;
          padding: 4px 12px;
          border-radius: 4px;
          font-size: 13px;
          color: #606266;
        }
      }
    }
    
    .info-section {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 16px;
      padding: 16px;
      background: #fafafa;
      border-radius: 8px;
      
      .price-info {
        .current-price {
          display: flex;
          align-items: baseline;
          
          .symbol {
            font-size: 14px;
            color: #f56c6c;
          }
          
          .value {
            font-size: 28px;
            font-weight: bold;
            color: #f56c6c;
          }
        }
        
        .original-price {
          font-size: 13px;
          color: #909399;
          text-decoration: line-through;
          margin-top: 4px;
        }
        
        .discount-badge {
          display: inline-block;
          margin-left: 8px;
          padding: 2px 8px;
          background: #fef0f0;
          color: #f56c6c;
          font-size: 12px;
          border-radius: 4px;
        }
      }
      
      .progress-info {
        flex: 1;
        margin: 0 24px;
        
        .progress-text {
          display: flex;
          align-items: baseline;
          margin-bottom: 8px;
          
          .current {
            font-size: 24px;
            font-weight: bold;
            color: #67c23a;
          }
          
          .separator {
            margin: 0 4px;
            color: #909399;
          }
          
          .min {
            font-size: 14px;
            color: #909399;
          }
        }
      }
      
      .time-info {
        display: flex;
        align-items: center;
        gap: 4px;
        font-size: 13px;
        color: #909399;
      }
    }
    
    .action-section {
      display: flex;
      justify-content: flex-end;
      gap: 12px;
    }
  }
  
  .pagination-section {
    margin-top: 20px;
    display: flex;
    justify-content: center;
  }
}
</style>
