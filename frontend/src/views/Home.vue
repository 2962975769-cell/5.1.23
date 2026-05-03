<template>
  <div class="home-container">
    <el-row :gutter="20">
      <el-col :span="16">
        <el-card class="search-card">
          <div class="search-section">
            <el-input
              v-model="searchKeyword"
              placeholder="搜索商家、菜品或拼单"
              size="large"
              clearable
              @clear="handleSearch"
              @keyup.enter="handleSearch"
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
              <template #append>
                <el-button type="primary" @click="handleSearch">
                  搜索
                </el-button>
              </template>
            </el-input>
            <div class="location-info">
              <el-icon><Location /></el-icon>
              <span>{{ currentAddress || '定位中...' }}</span>
              <el-button type="text" @click="refreshLocation">
                重新定位
              </el-button>
            </div>
          </div>
          
          <div class="quick-actions">
            <div class="action-item" @click="$router.push('/group-buy/create')">
              <div class="action-icon create-group">
                <el-icon><Plus /></el-icon>
              </div>
              <span>发起拼单</span>
            </div>
            <div class="action-item" @click="$router.push('/group-buy')">
              <div class="action-icon join-group">
                <el-icon><User /></el-icon>
              </div>
              <span>参加拼单</span>
            </div>
            <div class="action-item" @click="$router.push('/expired-food')">
              <div class="action-icon expired">
                <el-icon><Food /></el-icon>
              </div>
              <span>临期食援</span>
            </div>
            <div class="action-item" @click="$router.push('/map')">
              <div class="action-icon map">
                <el-icon><Location /></el-icon>
              </div>
              <span>热力地图</span>
            </div>
          </div>
        </el-card>

        <el-card class="section-card" v-if="activeGroupBuys.length > 0">
          <template #header>
            <div class="card-header">
              <span class="title">
                <el-icon color="#67c23a"><User /></el-icon>
                附近拼单中
              </span>
              <el-button type="primary" link @click="$router.push('/group-buy')">
                查看全部
              </el-button>
            </div>
          </template>
          
          <el-row :gutter="20">
            <el-col :span="8" v-for="groupBuy in activeGroupBuys" :key="groupBuy._id">
              <div class="group-buy-card card-hover" @click="$router.push(`/group-buy/${groupBuy._id}`)">
                <div class="card-header-info">
                  <span class="merchant-name">{{ groupBuy.merchant_name }}</span>
                  <el-tag :type="groupBuy.status === 'confirmed' ? 'success' : 'warning'" size="small">
                    {{ groupBuy.status === 'confirmed' ? '已成团' : '拼单中' }}
                  </el-tag>
                </div>
                <div class="dishes-list">
                  <span v-for="(dish, index) in groupBuy.dishes.slice(0, 2)" :key="index">
                    {{ dish.name }}
                  </span>
                  <span v-if="groupBuy.dishes.length > 2">...</span>
                </div>
                <div class="price-info">
                  <span class="discounted-price">¥{{ groupBuy.discounted_price }}</span>
                  <span class="original-price">¥{{ groupBuy.total_price }}</span>
                  <span class="discount-tag">{{ (groupBuy.discount_rate * 100).toFixed(0) }}折</span>
                </div>
                <div class="progress-info">
                  <el-progress
                    :percentage="(groupBuy.current_members / groupBuy.min_members) * 100"
                    :show-text="false"
                    :color="progressColor(groupBuy)"
                  />
                  <span class="progress-text">
                    {{ groupBuy.current_members }}/{{ groupBuy.min_members }}人
                  </span>
                </div>
              </div>
            </el-col>
          </el-row>
        </el-card>

        <el-card class="section-card" v-if="expiredFoods.length > 0">
          <template #header>
            <div class="card-header">
              <span class="title">
                <el-icon color="#e6a23c"><Food /></el-icon>
                临期食援
                <el-tag type="danger" effect="plain" size="small" class="urgent-tag">
                  仅剩2小时
                </el-tag>
              </span>
              <el-button type="primary" link @click="$router.push('/expired-food')">
                查看全部
              </el-button>
            </div>
          </template>
          
          <el-row :gutter="20">
            <el-col :span="6" v-for="food in expiredFoods.slice(0, 4)" :key="food._id">
              <div class="food-card card-hover" @click="$router.push(`/expired-food/${food._id}`)">
                <div class="food-image">
                  <el-icon size="48" color="#e6a23c"><Food /></el-icon>
                  <div class="time-badge">
                    <el-icon><Timer /></el-icon>
                    {{ food.time_remaining }}分钟
                  </div>
                </div>
                <div class="food-info">
                  <div class="food-name">{{ food.name }}</div>
                  <div class="food-price">
                    <span class="current">¥{{ food.discounted_price }}</span>
                    <span class="original">¥{{ food.original_price }}</span>
                    <span class="discount">3折</span>
                  </div>
                </div>
              </div>
            </el-col>
          </el-row>
        </el-card>

        <el-card class="section-card">
          <template #header>
            <div class="card-header">
              <span class="title">
                <el-icon color="#409eff"><OfficeBuilding /></el-icon>
                附近商家
              </span>
            </div>
          </template>
          
          <el-row :gutter="20">
            <el-col :span="8" v-for="merchant in nearbyMerchants" :key="merchant._id">
              <div class="merchant-card card-hover">
                <div class="merchant-avatar">
                  <el-avatar :size="64">
                    <el-icon size="32"><Shop /></el-icon>
                  </el-avatar>
                </div>
                <div class="merchant-info">
                  <div class="merchant-name">{{ merchant.name }}</div>
                  <div class="merchant-meta">
                    <el-rate v-model="merchant.rating" disabled :max="5" show-text />
                    <span>月售{{ merchant.order_count }}单</span>
                  </div>
                  <div class="merchant-categories">
                    <el-tag v-for="cat in merchant.categories.slice(0, 2)" :key="cat" size="small">
                      {{ cat }}
                    </el-tag>
                  </div>
                </div>
              </div>
            </el-col>
          </el-row>
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card class="stats-card">
          <template #header>
            <div class="card-header">
              <span class="title">
                <el-icon color="#67c23a"><Connection /></el-icon>
                我的环保成就
              </span>
            </div>
          </template>
          
          <div class="carbon-stats">
            <div class="stat-item">
              <div class="stat-icon carbon">
                <el-icon><Connection /></el-icon>
              </div>
              <div class="stat-content">
                <div class="stat-value">{{ userCarbonStats.carbon_saved_kg || 0 }}</div>
                <div class="stat-label">kg CO₂ 减少</div>
              </div>
            </div>
            <div class="stat-item">
              <div class="stat-icon food">
                <el-icon><Food /></el-icon>
              </div>
              <div class="stat-content">
                <div class="stat-value">¥{{ userCarbonStats.food_saved_rmb || 0 }}</div>
                <div class="stat-label">食材价值拯救</div>
              </div>
            </div>
            <div class="stat-item">
              <div class="stat-icon tree">
                <el-icon><OfficeBuilding /></el-icon>
              </div>
              <div class="stat-content">
                <div class="stat-value">{{ userCarbonStats.equivalent?.trees_planted || 0 }}</div>
                <div class="stat-label">相当于种树</div>
              </div>
            </div>
          </div>
          
          <el-button type="primary" class="view-more-btn" @click="$router.push('/carbon')">
            查看详细数据
          </el-button>
        </el-card>

        <el-card class="leaderboard-card">
          <template #header>
            <div class="card-header">
              <span class="title">
                <el-icon color="#f56c6c"><Trophy /></el-icon>
                环保排行榜
              </span>
            </div>
          </template>
          
          <div class="leaderboard-list">
            <div v-for="(item, index) in leaderboard" :key="index" class="leaderboard-item">
              <div class="rank" :class="'rank-' + (index + 1)">
                <span v-if="index < 3">{{ index + 1 }}</span>
                <span v-else>{{ index + 1 }}</span>
              </div>
              <el-avatar :size="36">
                <el-icon><User /></el-icon>
              </el-avatar>
              <div class="user-info">
                <div class="nickname">{{ item.nickname }}</div>
                <div class="carbon">{{ item.carbon_saved_text }}</div>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { useUserStore } from '@/stores/user'
import merchantApi from '@/api/merchant'
import groupBuyApi from '@/api/groupBuy'
import expiredFoodApi from '@/api/expiredFood'
import carbonApi from '@/api/carbon'
import amapApi from '@/api/amap'

const userStore = useUserStore()

const searchKeyword = ref('')
const currentAddress = ref('')
const currentLocation = reactive({ latitude: 39.9042, longitude: 116.4074 })

const activeGroupBuys = ref([])
const expiredFoods = ref([])
const nearbyMerchants = ref([])
const userCarbonStats = ref({})
const leaderboard = ref([])

const progressColor = (groupBuy) => {
  const ratio = groupBuy.current_members / groupBuy.min_members
  if (ratio >= 1) return '#67c23a'
  if (ratio >= 0.6) return '#e6a23c'
  return '#409eff'
}

const getLocation = () => {
  if ('geolocation' in navigator) {
    navigator.geolocation.getCurrentPosition(
      async (position) => {
        currentLocation.latitude = position.coords.latitude
        currentLocation.longitude = position.coords.longitude
        
        try {
          const response = await amapApi.reverseGeocode(
            currentLocation.latitude,
            currentLocation.longitude
          )
          currentAddress.value = response.data.data.formatted_address
        } catch (error) {
          currentAddress.value = '位置获取成功'
        }
        
        loadNearbyData()
      },
      (error) => {
        console.error('Location error:', error)
        loadNearbyData()
      },
      { enableHighAccuracy: true }
    )
  } else {
    loadNearbyData()
  }
}

const refreshLocation = () => {
  getLocation()
}

const handleSearch = () => {
  console.log('Search:', searchKeyword.value)
}

const loadNearbyData = async () => {
  const params = {
    latitude: currentLocation.latitude,
    longitude: currentLocation.longitude
  }
  
  try {
    const [groupBuyRes, foodRes, merchantRes] = await Promise.all([
      groupBuyApi.getNearby(params),
      expiredFoodApi.getNearby(params),
      merchantApi.getNearby(params)
    ])
    
    activeGroupBuys.value = groupBuyRes.data.data.group_buys || []
    expiredFoods.value = foodRes.data.data.items || []
    nearbyMerchants.value = merchantRes.data.data.merchants || []
  } catch (error) {
    console.error('Load data error:', error)
  }
}

const loadCarbonData = async () => {
  try {
    const [statsRes, leaderboardRes] = await Promise.all([
      carbonApi.getUserStats({ period: 'total' }),
      carbonApi.getLeaderboard({ period: 'week', limit: 5 })
    ])
    
    userCarbonStats.value = statsRes.data.data.stats || {}
    leaderboard.value = leaderboardRes.data.data.leaderboard || []
  } catch (error) {
    console.error('Load carbon data error:', error)
  }
}

onMounted(() => {
  getLocation()
  if (userStore.isLoggedIn) {
    loadCarbonData()
  }
})
</script>

<style lang="scss" scoped>
.home-container {
  .search-card {
    margin-bottom: 20px;
    
    .search-section {
      margin-bottom: 20px;
    }
    
    .location-info {
      margin-top: 12px;
      display: flex;
      align-items: center;
      gap: 8px;
      color: #909399;
      font-size: 14px;
    }
  }
  
  .quick-actions {
    display: flex;
    justify-content: space-around;
    padding-top: 20px;
    border-top: 1px solid #ebeef5;
    
    .action-item {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 8px;
      cursor: pointer;
      transition: all 0.3s ease;
      
      &:hover {
        transform: translateY(-4px);
      }
      
      .action-icon {
        width: 56px;
        height: 56px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 24px;
        
        &.create-group {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          color: #fff;
        }
        
        &.join-group {
          background: linear-gradient(135deg, #67c23a 0%, #85ce61 100%);
          color: #fff;
        }
        
        &.expired {
          background: linear-gradient(135deg, #e6a23c 0%, #f5c76d 100%);
          color: #fff;
        }
        
        &.map {
          background: linear-gradient(135deg, #409eff 0%, #66b1ff 100%);
          color: #fff;
        }
      }
      
      span {
        font-size: 14px;
        color: #606266;
      }
    }
  }
  
  .section-card {
    margin-bottom: 20px;
    
    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      
      .title {
        display: flex;
        align-items: center;
        gap: 8px;
        font-weight: bold;
        font-size: 16px;
        
        .urgent-tag {
          margin-left: 8px;
        }
      }
    }
  }
  
  .group-buy-card {
    padding: 16px;
    border-radius: 8px;
    background: #fafafa;
    border: 1px solid #ebeef5;
    
    .card-header-info {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 12px;
      
      .merchant-name {
        font-weight: bold;
        color: #303133;
      }
    }
    
    .dishes-list {
      color: #909399;
      font-size: 13px;
      margin-bottom: 12px;
    }
    
    .price-info {
      display: flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 12px;
      
      .discounted-price {
        font-size: 18px;
        font-weight: bold;
        color: #f56c6c;
      }
      
      .original-price {
        font-size: 13px;
        color: #909399;
        text-decoration: line-through;
      }
      
      .discount-tag {
        font-size: 12px;
        color: #f56c6c;
        background: #fef0f0;
        padding: 2px 6px;
        border-radius: 4px;
      }
    }
    
    .progress-info {
      display: flex;
      align-items: center;
      gap: 12px;
      
      .el-progress {
        flex: 1;
      }
      
      .progress-text {
        font-size: 13px;
        color: #606266;
      }
    }
  }
  
  .food-card {
    border-radius: 8px;
    overflow: hidden;
    border: 1px solid #ebeef5;
    
    .food-image {
      height: 120px;
      background: #fff7e6;
      display: flex;
      align-items: center;
      justify-content: center;
      position: relative;
      
      .time-badge {
        position: absolute;
        top: 8px;
        right: 8px;
        background: rgba(0, 0, 0, 0.6);
        color: #fff;
        padding: 4px 8px;
        border-radius: 4px;
        font-size: 12px;
        display: flex;
        align-items: center;
        gap: 4px;
      }
    }
    
    .food-info {
      padding: 12px;
      
      .food-name {
        font-weight: 500;
        color: #303133;
        margin-bottom: 8px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      
      .food-price {
        display: flex;
        align-items: center;
        gap: 6px;
        
        .current {
          font-size: 16px;
          font-weight: bold;
          color: #e6a23c;
        }
        
        .original {
          font-size: 12px;
          color: #909399;
          text-decoration: line-through;
        }
        
        .discount {
          font-size: 11px;
          color: #e6a23c;
          background: #fdf6ec;
          padding: 1px 4px;
          border-radius: 2px;
        }
      }
    }
  }
  
  .merchant-card {
    display: flex;
    gap: 16px;
    padding: 16px;
    border-radius: 8px;
    background: #fafafa;
    border: 1px solid #ebeef5;
    
    .merchant-info {
      flex: 1;
      
      .merchant-name {
        font-weight: bold;
        color: #303133;
        margin-bottom: 8px;
      }
      
      .merchant-meta {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 8px;
        font-size: 13px;
        color: #909399;
      }
    }
  }
  
  .stats-card {
    margin-bottom: 20px;
    
    .carbon-stats {
      display: flex;
      flex-direction: column;
      gap: 16px;
      
      .stat-item {
        display: flex;
        align-items: center;
        gap: 16px;
        
        .stat-icon {
          width: 48px;
          height: 48px;
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 24px;
          
          &.carbon {
            background: #e1f3d8;
            color: #67c23a;
          }
          
          &.food {
            background: #fdf6ec;
            color: #e6a23c;
          }
          
          &.tree {
            background: #ecf5ff;
            color: #409eff;
          }
        }
        
        .stat-content {
          .stat-value {
            font-size: 20px;
            font-weight: bold;
            color: #303133;
          }
          
          .stat-label {
            font-size: 13px;
            color: #909399;
          }
        }
      }
    }
    
    .view-more-btn {
      width: 100%;
      margin-top: 16px;
    }
  }
  
  .leaderboard-card {
    .leaderboard-list {
      display: flex;
      flex-direction: column;
      gap: 12px;
      
      .leaderboard-item {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 8px;
        border-radius: 8px;
        transition: background 0.3s ease;
        
        &:hover {
          background: #f5f7fa;
        }
        
        .rank {
          width: 28px;
          height: 28px;
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          font-weight: bold;
          font-size: 14px;
          color: #606266;
          background: #f0f2f5;
          
          &.rank-1 {
            background: linear-gradient(135deg, #ffd700 0%, #ffed4e 100%);
            color: #fff;
          }
          
          &.rank-2 {
            background: linear-gradient(135deg, #c0c0c0 0%, #e8e8e8 100%);
            color: #fff;
          }
          
          &.rank-3 {
            background: linear-gradient(135deg, #cd7f32 0%, #d4a76a 100%);
            color: #fff;
          }
        }
        
        .user-info {
          flex: 1;
          
          .nickname {
            font-size: 14px;
            color: #303133;
          }
          
          .carbon {
            font-size: 12px;
            color: #909399;
          }
        }
      }
    }
  }
}
</style>
