<template>
  <div class="reports">
    <div class="page-header">
      <h2>{{ t('reports.title') }}</h2>
      <p>{{ t('reports.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="hasError" class="error">{{ t('reports.loadError') }}</div>
    <div v-else>
      <!-- Quarterly Performance -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.quarterly.title') }}</h3>
        </div>
        <div v-if="quarterlyData.length === 0" class="empty-state">{{ t('common.noData') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('reports.quarterly.quarter') }}</th>
                <th>{{ t('reports.quarterly.totalOrders') }}</th>
                <th>{{ t('reports.quarterly.totalRevenue') }}</th>
                <th>{{ t('reports.quarterly.avgOrderValue') }}</th>
                <th>{{ t('reports.quarterly.fulfillmentRate') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="q in quarterlyData" :key="q.quarter">
                <td><strong>{{ q.quarter }}</strong></td>
                <td>{{ formatCount(q.total_orders) }}</td>
                <td>{{ formatMoney(q.total_revenue) }}</td>
                <td>{{ formatMoney(q.avg_order_value) }}</td>
                <td>
                  <span :class="getFulfillmentClass(q.fulfillment_rate)">
                    {{ formatPercent(q.fulfillment_rate) }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Monthly Trends Chart -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.trend.title') }}</h3>
        </div>
        <div v-if="monthlyRows.length === 0" class="empty-state">{{ t('common.noData') }}</div>
        <div v-else class="chart-container">
          <div class="bar-chart" role="img" :aria-label="chartAriaLabel">
            <div v-for="month in monthlyRows" :key="month.month" class="bar-wrapper">
              <div class="bar-container">
                <div
                  class="bar"
                  :style="{ height: month.barHeight + '%' }"
                  :title="month.label + ': ' + formatMoney(month.revenue)"
                ></div>
              </div>
              <div class="bar-label">{{ month.label }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Month-over-Month Comparison -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.mom.title') }}</h3>
        </div>
        <div v-if="monthlyRows.length === 0" class="empty-state">{{ t('common.noData') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('reports.mom.month') }}</th>
                <th>{{ t('reports.mom.orders') }}</th>
                <th>{{ t('reports.mom.revenue') }}</th>
                <th>{{ t('reports.mom.change') }}</th>
                <th>{{ t('reports.mom.growthRate') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="month in monthlyRows" :key="month.month">
                <td><strong>{{ month.label }}</strong></td>
                <td>{{ formatCount(month.order_count) }}</td>
                <td>{{ formatMoney(month.revenue) }}</td>
                <td>
                  <span v-if="month.previous" :class="getChangeClass(month.change)">
                    {{ formatChange(month.change) }}
                  </span>
                  <span v-else>-</span>
                </td>
                <td>
                  <span v-if="month.previous" :class="getChangeClass(month.change)">
                    {{ formatGrowthRate(month.change, month.previous.revenue) }}
                  </span>
                  <span v-else>-</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Summary Stats -->
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.stats.totalRevenue') }}</div>
          <div class="stat-value">{{ formatMoney(totalRevenue) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.stats.avgMonthlyRevenue') }}</div>
          <div class="stat-value">{{ formatMoney(avgMonthlyRevenue) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.stats.totalOrders') }}</div>
          <div class="stat-value">{{ formatCount(totalOrders) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.stats.bestQuarter') }}</div>
          <div class="stat-value">{{ bestQuarter || '-' }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
import { formatCurrency } from '../utils/currency'

// Order matches the YYYY-MM month number (index 0 = January)
const MONTH_KEYS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']

export default {
  name: 'Reports',
  setup() {
    const { t, currentCurrency, currentLocale } = useI18n()

    const loading = ref(true)
    // Flag (not a message) so the text is translated at render time and follows language switches
    const hasError = ref(false)
    const quarterlyData = ref([])
    const monthlyData = ref([])

    // Use shared filters
    const {
      selectedPeriod,
      selectedLocation,
      selectedCategory,
      selectedStatus,
      getCurrentFilters
    } = useFilters()

    // Intl locale tag for number formatting
    const numberLocale = computed(() => (currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'))

    // Guards against an older, slower request overwriting the result of a newer one
    // when filters change quickly.
    let requestId = 0

    const loadData = async () => {
      const thisRequest = ++requestId
      try {
        loading.value = true
        hasError.value = false
        const filters = getCurrentFilters()
        const [quarterly, monthly] = await Promise.all([
          api.getQuarterlyReport(filters),
          api.getMonthlyTrends(filters)
        ])
        if (thisRequest !== requestId) return
        // Defensive: treat anything that is not an array as "no data"
        quarterlyData.value = Array.isArray(quarterly) ? quarterly : []
        monthlyData.value = Array.isArray(monthly) ? monthly : []
      } catch (err) {
        if (thisRequest !== requestId) return
        hasError.value = true
        console.error('Load error:', err)
      } finally {
        if (thisRequest === requestId) loading.value = false
      }
    }

    // Reload when any global filter changes
    watch([selectedPeriod, selectedLocation, selectedCategory, selectedStatus], () => {
      loadData()
    })

    onMounted(() => {
      loadData()
    })

    // ---- Formatting helpers ----

    // Coerce API values to finite numbers so a null/undefined field cannot throw
    const toNumber = (value) => {
      const n = Number(value)
      return Number.isFinite(n) ? n : 0
    }

    // Amounts are stored in USD; formatCurrency converts to JPY when needed
    const formatMoney = (amount) => formatCurrency(toNumber(amount), currentCurrency.value)

    const formatCount = (value) => toNumber(value).toLocaleString(numberLocale.value)

    const formatPercent = (value) =>
      toNumber(value).toLocaleString(numberLocale.value, { maximumFractionDigits: 1 }) + '%'

    // Convert 'YYYY-MM' to a localized label. Parsed with a strict pattern instead of
    // Date so that malformed input falls back to the raw string and timezone shifts
    // cannot move a month boundary.
    const formatMonth = (monthStr) => {
      const match = /^(\d{4})-(0[1-9]|1[0-2])$/.exec(String(monthStr))
      if (!match) return String(monthStr ?? '')
      return t('reports.monthLabel', {
        month: t(`months.${MONTH_KEYS[Number(match[2]) - 1]}`),
        year: match[1]
      })
    }

    const getFulfillmentClass = (rate) => {
      const value = toNumber(rate)
      if (value >= 90) return 'badge success'
      if (value >= 75) return 'badge warning'
      return 'badge danger'
    }

    const getChangeClass = (change) => {
      if (change > 0) return 'positive-change'
      if (change < 0) return 'negative-change'
      return ''
    }

    // The change is converted to the active currency like every other amount
    const formatChange = (change) => {
      if (change > 0) return '+' + formatMoney(change)
      if (change < 0) return '-' + formatMoney(Math.abs(change))
      return formatMoney(0)
    }

    const formatGrowthRate = (change, previousRevenue) => {
      const previous = toNumber(previousRevenue)
      // Growth from a zero base is undefined
      if (previous === 0) return t('reports.notAvailable')
      const rate = (change / previous) * 100
      const sign = rate > 0 ? '+' : ''
      return sign + rate.toFixed(1) + '%'
    }

    // ---- Derived data ----

    // Highest monthly revenue, computed once instead of per bar
    const maxRevenue = computed(() =>
      monthlyData.value.reduce((max, m) => Math.max(max, toNumber(m.revenue)), 0)
    )

    // One row per month with its label, bar height and delta vs the previous month
    // Index of a 'YYYY-MM' string on a continuous month axis (year * 12 + month), or null
    // if malformed. Integer arithmetic only, so no Date/timezone issues.
    const monthIndex = (monthStr) => {
      const match = /^(\d{4})-(0[1-9]|1[0-2])$/.exec(String(monthStr))
      return match ? Number(match[1]) * 12 + Number(match[2]) : null
    }

    const monthlyRows = computed(() =>
      monthlyData.value.map((m, i, arr) => {
        const revenue = toNumber(m.revenue)
        // The API omits months without orders, so the previous array row is not necessarily
        // the previous calendar month. Only compare against the directly adjacent month.
        const candidate = i > 0 ? arr[i - 1] : null
        const idx = monthIndex(m.month)
        const prevIdx = candidate ? monthIndex(candidate.month) : null
        const previous = idx !== null && prevIdx !== null && idx - prevIdx === 1 ? candidate : null
        return {
          ...m,
          revenue,
          label: formatMonth(m.month),
          // Percentage of .bar-container, so the pixel height is defined only in CSS
          barHeight: maxRevenue.value > 0 ? (revenue / maxRevenue.value) * 100 : 0,
          previous: previous ? { revenue: toNumber(previous.revenue) } : null,
          change: previous ? revenue - toNumber(previous.revenue) : 0
        }
      })
    )

    const totalRevenue = computed(() =>
      monthlyData.value.reduce((sum, m) => sum + toNumber(m.revenue), 0)
    )

    const avgMonthlyRevenue = computed(() =>
      monthlyData.value.length > 0 ? totalRevenue.value / monthlyData.value.length : 0
    )

    const totalOrders = computed(() =>
      monthlyData.value.reduce((sum, m) => sum + toNumber(m.order_count), 0)
    )

    // Empty string when there is no quarter with revenue
    const bestQuarter = computed(() => {
      let best = ''
      let bestRevenue = 0
      for (const q of quarterlyData.value) {
        const revenue = toNumber(q.total_revenue)
        if (revenue > bestRevenue) {
          bestRevenue = revenue
          best = q.quarter
        }
      }
      return best
    })

    // Screen-reader summary of the CSS bar chart (the table below holds the full data)
    const chartAriaLabel = computed(() => {
      const rows = monthlyRows.value
      if (rows.length === 0) return t('common.noData')
      return t('reports.chartAriaLabel', {
        count: rows.length,
        first: rows[0].label,
        last: rows[rows.length - 1].label,
        peak: formatMoney(maxRevenue.value)
      })
    })

    return {
      t,
      loading,
      hasError,
      quarterlyData,
      monthlyRows,
      totalRevenue,
      avgMonthlyRevenue,
      totalOrders,
      bestQuarter,
      chartAriaLabel,
      formatMoney,
      formatCount,
      formatPercent,
      formatChange,
      formatGrowthRate,
      getFulfillmentClass,
      getChangeClass
    }
  }
}
</script>

<style scoped>
/* Shared page styles (.card, .stats-grid, .badge, .loading, .error, ...) live in App.vue */
.reports {
  padding: 0;
}

.empty-state {
  text-align: center;
  padding: 2rem;
  color: #64748b;
}

.chart-container {
  padding: 2rem 1rem;
  min-height: 300px;
}

.bar-chart {
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  height: 250px;
  gap: 0.5rem;
}

.bar-wrapper {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  max-width: 80px;
}

.bar-container {
  height: 200px;
  display: flex;
  align-items: flex-end;
  width: 100%;
}

.bar {
  width: 100%;
  background: linear-gradient(to top, #3b82f6, #60a5fa);
  border-radius: 4px 4px 0 0;
  transition: height 0.3s;
  cursor: pointer;
}

.bar:hover {
  background: linear-gradient(to top, #2563eb, #3b82f6);
}

.bar-label {
  font-size: 0.75rem;
  color: #64748b;
  text-align: center;
  transform: rotate(-45deg);
  white-space: nowrap;
  margin-top: 1.5rem;
}

.positive-change {
  color: #16a34a;
  font-weight: 600;
}

.negative-change {
  color: #dc2626;
  font-weight: 600;
}
</style>
