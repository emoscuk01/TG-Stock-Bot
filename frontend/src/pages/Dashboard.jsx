import { useState, useEffect } from "react";
import { 
  Package, 
  TrendingUp, 
  DollarSign, 
  Clock,
  Sun,
  Snowflake,
  Leaf
} from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { statsApi, inventoryApi } from "../lib/api";
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell
} from "recharts";

const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [recentItems, setRecentItems] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [statsRes, recentRes] = await Promise.all([
        statsApi.getDashboard(),
        inventoryApi.getAll({ limit: 5 })
      ]);
      setStats(statsRes.data);
      setRecentItems(recentRes.data);
    } catch (error) {
      console.error("Dashboard data fetch error:", error);
    } finally {
      setLoading(false);
    }
  };

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('tr-TR', {
      style: 'currency',
      currency: 'TRY',
      minimumFractionDigits: 0
    }).format(value || 0);
  };

  const CHART_COLORS = ['#F97316', '#10B981', '#3B82F6', '#F59E0B', '#8B5CF6', '#EC4899'];

  const brandChartData = stats?.by_brand 
    ? Object.entries(stats.by_brand).map(([name, value]) => ({ name, value }))
    : [];

  const seasonChartData = stats?.by_season
    ? Object.entries(stats.by_season).map(([name, value]) => ({ name, value }))
    : [];

  const getSeasonIcon = (season) => {
    switch (season) {
      case 'Yazlık': return <Sun className="w-4 h-4 text-orange-400" />;
      case 'Kışlık': return <Snowflake className="w-4 h-4 text-blue-400" />;
      default: return <Leaf className="w-4 h-4 text-purple-400" />;
    }
  };

  if (loading) {
    return (
      <div className="space-y-6" data-testid="dashboard-loading">
        <div className="h-8 w-48 skeleton" />
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-32 skeleton" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8 animate-fade-in-up" data-testid="dashboard-page">
      {/* Header */}
      <div>
        <h1 className="font-heading text-3xl font-bold tracking-tight">Dashboard</h1>
        <p className="text-muted-foreground mt-1">Lastik envanterinizin genel görünümü</p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card className="stat-card" data-testid="stat-total-items">
          <CardContent className="p-0">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-sm font-medium text-muted-foreground uppercase tracking-wide">
                  Toplam Kayıt
                </p>
                <p className="text-3xl font-bold font-heading mt-2">
                  {stats?.total_items || 0}
                </p>
              </div>
              <div className="stat-card-icon">
                <Package className="w-6 h-6" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="stat-card" data-testid="stat-total-quantity">
          <CardContent className="p-0">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-sm font-medium text-muted-foreground uppercase tracking-wide">
                  Toplam Adet
                </p>
                <p className="text-3xl font-bold font-heading mt-2">
                  {stats?.total_quantity || 0}
                </p>
              </div>
              <div className="stat-card-icon">
                <TrendingUp className="w-6 h-6" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="stat-card" data-testid="stat-total-value">
          <CardContent className="p-0">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-sm font-medium text-muted-foreground uppercase tracking-wide">
                  Toplam Değer
                </p>
                <p className="text-2xl font-bold font-heading mt-2">
                  {formatCurrency(stats?.total_value)}
                </p>
              </div>
              <div className="stat-card-icon">
                <DollarSign className="w-6 h-6" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="stat-card" data-testid="stat-recent">
          <CardContent className="p-0">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-sm font-medium text-muted-foreground uppercase tracking-wide">
                  Son 7 Gün
                </p>
                <p className="text-3xl font-bold font-heading mt-2">
                  +{stats?.recent_additions || 0}
                </p>
              </div>
              <div className="stat-card-icon">
                <Clock className="w-6 h-6" />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Brand Distribution */}
        <Card className="chart-container" data-testid="chart-brands">
          <CardHeader className="pb-2">
            <CardTitle className="font-heading text-lg">Marka Dağılımı</CardTitle>
          </CardHeader>
          <CardContent>
            {brandChartData.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={brandChartData} layout="vertical">
                  <XAxis type="number" stroke="#64748b" fontSize={12} />
                  <YAxis 
                    type="category" 
                    dataKey="name" 
                    stroke="#64748b" 
                    fontSize={12}
                    width={100}
                  />
                  <Tooltip 
                    contentStyle={{ 
                      background: '#18181B', 
                      border: '1px solid #27272A',
                      borderRadius: '8px'
                    }}
                    labelStyle={{ color: '#fff' }}
                  />
                  <Bar 
                    dataKey="value" 
                    fill="#F97316" 
                    radius={[0, 4, 4, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-[300px] flex items-center justify-center text-muted-foreground">
                Henüz veri yok
              </div>
            )}
          </CardContent>
        </Card>

        {/* Season Distribution */}
        <Card className="chart-container" data-testid="chart-seasons">
          <CardHeader className="pb-2">
            <CardTitle className="font-heading text-lg">Mevsim Dağılımı</CardTitle>
          </CardHeader>
          <CardContent>
            {seasonChartData.length > 0 ? (
              <div className="flex items-center gap-8">
                <ResponsiveContainer width="60%" height={250}>
                  <PieChart>
                    <Pie
                      data={seasonChartData}
                      cx="50%"
                      cy="50%"
                      innerRadius={60}
                      outerRadius={100}
                      paddingAngle={2}
                      dataKey="value"
                    >
                      {seasonChartData.map((entry, index) => (
                        <Cell 
                          key={entry.name} 
                          fill={CHART_COLORS[index % CHART_COLORS.length]} 
                        />
                      ))}
                    </Pie>
                    <Tooltip 
                      contentStyle={{ 
                        background: '#18181B', 
                        border: '1px solid #27272A',
                        borderRadius: '8px'
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
                <div className="flex-1 space-y-3">
                  {seasonChartData.map((item, index) => (
                    <div key={item.name} className="flex items-center gap-3">
                      <div 
                        className="w-3 h-3 rounded-full"
                        style={{ backgroundColor: CHART_COLORS[index % CHART_COLORS.length] }}
                      />
                      <div className="flex items-center gap-2 flex-1">
                        {getSeasonIcon(item.name)}
                        <span className="text-sm">{item.name || 'Belirtilmemiş'}</span>
                      </div>
                      <span className="font-mono text-sm text-muted-foreground">
                        {item.value}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="h-[250px] flex items-center justify-center text-muted-foreground">
                Henüz veri yok
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Recent Additions */}
      <Card className="chart-container" data-testid="recent-additions">
        <CardHeader className="pb-2">
          <CardTitle className="font-heading text-lg">Son Eklenenler</CardTitle>
        </CardHeader>
        <CardContent>
          {recentItems.length > 0 ? (
            <div className="space-y-4">
              {recentItems.map((item) => {
                const specs = item.specs || {};
                const size = `${specs.width || '-'}/${specs.aspect_ratio || '-'}R${specs.diameter || '-'}`;
                
                return (
                  <div 
                    key={item.id}
                    className="flex items-center justify-between p-4 rounded-md bg-secondary/30 hover:bg-secondary/50 transition-colors"
                    data-testid={`recent-item-${item.id}`}
                  >
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 rounded-md bg-primary/10 flex items-center justify-center">
                        <Package className="w-6 h-6 text-primary" />
                      </div>
                      <div>
                        <p className="font-medium">
                          {specs.brand || 'Bilinmiyor'} {specs.model || ''}
                        </p>
                        <p className="text-sm text-muted-foreground font-mono">
                          {size} {specs.load_speed_index || ''}
                        </p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="font-mono font-medium">{specs.quantity || 0} adet</p>
                      <p className="text-sm text-muted-foreground">
                        {formatCurrency(specs.price)} /adet
                      </p>
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="py-8 text-center text-muted-foreground">
              Henüz kayıt yok. Telegram botunu kullanarak lastik ekleyin.
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default Dashboard;
