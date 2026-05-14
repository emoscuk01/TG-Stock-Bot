import { useState, useEffect, useCallback } from "react";
import { 
  Search, 
  Filter, 
  Download, 
  Package,
  Sun,
  Snowflake,
  Leaf,
  X,
  ChevronLeft,
  ChevronRight,
  Trash2,
  Eye,
  FileSpreadsheet,
  FileText
} from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Badge } from "../components/ui/badge";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "../components/ui/select";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "../components/ui/dialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "../components/ui/dropdown-menu";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "../components/ui/alert-dialog";
import { inventoryApi, statsApi, exportApi, getPhotoUrl } from "../lib/api";
import { toast } from "sonner";

const ITEMS_PER_PAGE = 10;

const Inventory = () => {
  const [items, setItems] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(0);
  
  // Filters
  const [search, setSearch] = useState("");
  const [brandFilter, setBrandFilter] = useState("");
  const [seasonFilter, setSeasonFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [brands, setBrands] = useState([]);
  
  // Modals
  const [selectedItem, setSelectedItem] = useState(null);
  const [deleteItem, setDeleteItem] = useState(null);
  const [showFilters, setShowFilters] = useState(false);

  const fetchItems = useCallback(async () => {
    setLoading(true);
    try {
      const params = {
        skip: page * ITEMS_PER_PAGE,
        limit: ITEMS_PER_PAGE,
        search: search || undefined,
        brand: brandFilter || undefined,
        season: seasonFilter || undefined,
        status: statusFilter || undefined,
      };
      
      const [itemsRes, countRes] = await Promise.all([
        inventoryApi.getAll(params),
        inventoryApi.getCount(params)
      ]);
      
      setItems(itemsRes.data);
      setTotalCount(countRes.data.count);
    } catch (error) {
      console.error("Fetch error:", error);
      toast.error("Veriler yüklenirken hata oluştu");
    } finally {
      setLoading(false);
    }
  }, [page, search, brandFilter, seasonFilter, statusFilter]);

  useEffect(() => {
    fetchItems();
  }, [fetchItems]);

  useEffect(() => {
    statsApi.getBrands().then(res => setBrands(res.data)).catch(() => {});
  }, []);

  const handleSearch = (e) => {
    setSearch(e.target.value);
    setPage(0);
  };

  const handleDelete = async () => {
    if (!deleteItem) return;
    
    try {
      await inventoryApi.delete(deleteItem.id);
      toast.success("Kayıt silindi");
      setDeleteItem(null);
      fetchItems();
    } catch (error) {
      toast.error("Silme işlemi başarısız");
    }
  };

  const handleExport = (type) => {
    const url = type === 'excel' ? exportApi.excel() : exportApi.csv();
    window.open(url, '_blank');
    toast.success(`${type === 'excel' ? 'Excel' : 'CSV'} dosyası indiriliyor...`);
  };

  const clearFilters = () => {
    setSearch("");
    setBrandFilter("");
    setSeasonFilter("");
    setStatusFilter("");
    setPage(0);
  };

  const hasActiveFilters = search || brandFilter || seasonFilter || statusFilter;
  const totalPages = Math.ceil(totalCount / ITEMS_PER_PAGE);

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('tr-TR', {
      style: 'currency',
      currency: 'TRY',
      minimumFractionDigits: 0
    }).format(value || 0);
  };

  const getSeasonBadge = (season) => {
    switch (season) {
      case 'Yazlık':
        return (
          <Badge variant="outline" className="season-yazlik gap-1">
            <Sun className="w-3 h-3" /> Yazlık
          </Badge>
        );
      case 'Kışlık':
        return (
          <Badge variant="outline" className="season-kislik gap-1">
            <Snowflake className="w-3 h-3" /> Kışlık
          </Badge>
        );
      default:
        return (
          <Badge variant="outline" className="season-dort-mevsim gap-1">
            <Leaf className="w-3 h-3" /> 4 Mevsim
          </Badge>
        );
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'in_stock':
        return <Badge variant="outline" className="badge-in-stock">Stokta</Badge>;
      case 'sold':
        return <Badge variant="outline" className="badge-sold">Satıldı</Badge>;
      case 'reserved':
        return <Badge variant="outline" className="badge-reserved">Rezerve</Badge>;
      default:
        return <Badge variant="outline">{status}</Badge>;
    }
  };

  return (
    <div className="space-y-6 animate-fade-in-up" data-testid="inventory-page">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="font-heading text-3xl font-bold tracking-tight">Envanter</h1>
          <p className="text-muted-foreground mt-1">
            {totalCount} lastik kaydı bulundu
          </p>
        </div>
        
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button className="btn-glow gap-2" data-testid="export-btn">
              <Download className="w-4 h-4" />
              Dışa Aktar
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuItem onClick={() => handleExport('excel')} data-testid="export-excel">
              <FileSpreadsheet className="w-4 h-4 mr-2" />
              Excel (.xlsx)
            </DropdownMenuItem>
            <DropdownMenuItem onClick={() => handleExport('csv')} data-testid="export-csv">
              <FileText className="w-4 h-4 mr-2" />
              CSV
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>

      {/* Search & Filters */}
      <Card className="bg-card border-border">
        <CardContent className="p-4">
          <div className="flex flex-col lg:flex-row gap-4">
            {/* Search */}
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
              <Input
                placeholder="Marka, model veya boyut ara..."
                value={search}
                onChange={handleSearch}
                className="pl-10 bg-secondary/50"
                data-testid="search-input"
              />
            </div>

            {/* Filter Toggle (Mobile) */}
            <Button
              variant="outline"
              className="lg:hidden gap-2"
              onClick={() => setShowFilters(!showFilters)}
              data-testid="filter-toggle"
            >
              <Filter className="w-4 h-4" />
              Filtreler
              {hasActiveFilters && (
                <span className="w-2 h-2 rounded-full bg-primary" />
              )}
            </Button>

            {/* Filters */}
            <div className={`flex flex-col lg:flex-row gap-4 ${showFilters ? 'block' : 'hidden lg:flex'}`}>
              <Select value={brandFilter} onValueChange={setBrandFilter}>
                <SelectTrigger className="w-full lg:w-[180px]" data-testid="brand-filter">
                  <SelectValue placeholder="Marka" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Tüm Markalar</SelectItem>
                  {brands.map(brand => (
                    <SelectItem key={brand} value={brand}>{brand}</SelectItem>
                  ))}
                </SelectContent>
              </Select>

              <Select value={seasonFilter} onValueChange={setSeasonFilter}>
                <SelectTrigger className="w-full lg:w-[180px]" data-testid="season-filter">
                  <SelectValue placeholder="Mevsim" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Tüm Mevsimler</SelectItem>
                  <SelectItem value="Yazlık">Yazlık</SelectItem>
                  <SelectItem value="Kışlık">Kışlık</SelectItem>
                  <SelectItem value="Dört Mevsim">Dört Mevsim</SelectItem>
                </SelectContent>
              </Select>

              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger className="w-full lg:w-[150px]" data-testid="status-filter">
                  <SelectValue placeholder="Durum" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Tümü</SelectItem>
                  <SelectItem value="in_stock">Stokta</SelectItem>
                  <SelectItem value="sold">Satıldı</SelectItem>
                  <SelectItem value="reserved">Rezerve</SelectItem>
                </SelectContent>
              </Select>

              {hasActiveFilters && (
                <Button 
                  variant="ghost" 
                  size="icon"
                  onClick={clearFilters}
                  data-testid="clear-filters"
                >
                  <X className="w-4 h-4" />
                </Button>
              )}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Table */}
      <Card className="bg-card border-border overflow-hidden">
        <div className="overflow-x-auto">
          <table className="data-table" data-testid="inventory-table">
            <thead>
              <tr>
                <th>Lastik</th>
                <th>Boyut</th>
                <th>Mevsim</th>
                <th>DOT</th>
                <th className="text-right">Adet</th>
                <th className="text-right">Fiyat</th>
                <th>Durum</th>
                <th className="text-right">İşlemler</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                [...Array(5)].map((_, i) => (
                  <tr key={i}>
                    <td colSpan={8}>
                      <div className="h-12 skeleton" />
                    </td>
                  </tr>
                ))
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={8}>
                    <div className="empty-state">
                      <div className="empty-state-icon">
                        <Package className="w-8 h-8" />
                      </div>
                      <h3 className="font-heading font-bold text-lg">Kayıt Bulunamadı</h3>
                      <p className="text-muted-foreground mt-1">
                        {hasActiveFilters 
                          ? "Filtreleri temizleyerek tüm kayıtları görüntüleyebilirsiniz."
                          : "Telegram botunu kullanarak lastik ekleyebilirsiniz."}
                      </p>
                    </div>
                  </td>
                </tr>
              ) : (
                items.map((item, index) => {
                  const specs = item.specs || {};
                  const size = `${specs.width || '-'}/${specs.aspect_ratio || '-'}R${specs.diameter || '-'}`;
                  
                  return (
                    <tr 
                      key={item.id} 
                      className="table-row"
                      style={{ animationDelay: `${index * 50}ms` }}
                      data-testid={`inventory-row-${item.id}`}
                    >
                      <td>
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 rounded-md bg-primary/10 flex items-center justify-center shrink-0">
                            <Package className="w-5 h-5 text-primary" />
                          </div>
                          <div>
                            <p className="font-medium">{specs.brand || 'Bilinmiyor'}</p>
                            <p className="text-sm text-muted-foreground">{specs.model || '-'}</p>
                          </div>
                        </div>
                      </td>
                      <td>
                        <span className="font-mono">{size}</span>
                        <span className="text-muted-foreground ml-1">{specs.load_speed_index || ''}</span>
                      </td>
                      <td>{getSeasonBadge(specs.season)}</td>
                      <td>
                        <span className="font-mono">{specs.dot_year || '-'}</span>
                      </td>
                      <td className="text-numeric">{specs.quantity || 0}</td>
                      <td className="text-numeric">{formatCurrency(specs.price)}</td>
                      <td>{getStatusBadge(item.status)}</td>
                      <td>
                        <div className="flex items-center justify-end gap-2">
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => setSelectedItem(item)}
                            data-testid={`view-btn-${item.id}`}
                          >
                            <Eye className="w-4 h-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="text-destructive hover:text-destructive"
                            onClick={() => setDeleteItem(item)}
                            data-testid={`delete-btn-${item.id}`}
                          >
                            <Trash2 className="w-4 h-4" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between p-4 border-t border-border">
            <p className="text-sm text-muted-foreground">
              Sayfa {page + 1} / {totalPages}
            </p>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="icon"
                disabled={page === 0}
                onClick={() => setPage(p => p - 1)}
                data-testid="prev-page"
              >
                <ChevronLeft className="w-4 h-4" />
              </Button>
              <Button
                variant="outline"
                size="icon"
                disabled={page >= totalPages - 1}
                onClick={() => setPage(p => p + 1)}
                data-testid="next-page"
              >
                <ChevronRight className="w-4 h-4" />
              </Button>
            </div>
          </div>
        )}
      </Card>

      {/* Detail Modal */}
      <Dialog open={!!selectedItem} onOpenChange={() => setSelectedItem(null)}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto" data-testid="detail-modal">
          <DialogHeader>
            <DialogTitle className="font-heading">
              {selectedItem?.specs?.brand} {selectedItem?.specs?.model}
            </DialogTitle>
          </DialogHeader>
          
          {selectedItem && (
            <div className="space-y-6">
              {/* Photos */}
              {selectedItem.photos && selectedItem.photos.length > 0 && (
                <div>
                  <h4 className="text-sm font-medium text-muted-foreground mb-3">Fotoğraflar</h4>
                  <div className="photo-grid">
                    {selectedItem.photos.map((photo, idx) => (
                      <div key={idx} className="photo-item">
                        <img 
                          src={getPhotoUrl(photo)} 
                          alt={`Lastik ${idx + 1}`}
                          onError={(e) => e.target.src = '/placeholder.jpg'}
                        />
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Specs */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <p className="text-sm text-muted-foreground">Marka</p>
                  <p className="font-medium">{selectedItem.specs?.brand || '-'}</p>
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">Model</p>
                  <p className="font-medium">{selectedItem.specs?.model || '-'}</p>
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">Boyut</p>
                  <p className="font-mono">
                    {selectedItem.specs?.width}/{selectedItem.specs?.aspect_ratio}R{selectedItem.specs?.diameter}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">Hız Endeksi</p>
                  <p className="font-mono">{selectedItem.specs?.load_speed_index || '-'}</p>
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">Mevsim</p>
                  {getSeasonBadge(selectedItem.specs?.season)}
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">DOT Yılı</p>
                  <p className="font-mono">{selectedItem.specs?.dot_year || '-'}</p>
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">Adet</p>
                  <p className="font-mono text-lg">{selectedItem.specs?.quantity || 0}</p>
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">Fiyat</p>
                  <p className="font-mono text-lg text-primary">
                    {formatCurrency(selectedItem.specs?.price)}
                  </p>
                </div>
              </div>

              {selectedItem.specs?.condition_desc && (
                <div>
                  <p className="text-sm text-muted-foreground mb-1">Durum Açıklaması</p>
                  <p className="text-sm">{selectedItem.specs.condition_desc}</p>
                </div>
              )}

              <div className="flex items-center justify-between pt-4 border-t border-border">
                <div>
                  <p className="text-sm text-muted-foreground">Durum</p>
                  {getStatusBadge(selectedItem.status)}
                </div>
                <div className="text-right">
                  <p className="text-sm text-muted-foreground">Toplam Değer</p>
                  <p className="font-mono text-lg">
                    {formatCurrency((selectedItem.specs?.quantity || 0) * (selectedItem.specs?.price || 0))}
                  </p>
                </div>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Delete Confirmation */}
      <AlertDialog open={!!deleteItem} onOpenChange={() => setDeleteItem(null)}>
        <AlertDialogContent data-testid="delete-dialog">
          <AlertDialogHeader>
            <AlertDialogTitle>Kaydı Sil</AlertDialogTitle>
            <AlertDialogDescription>
              {deleteItem?.specs?.brand} {deleteItem?.specs?.model} kaydını silmek istediğinize emin misiniz? 
              Bu işlem geri alınamaz.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>İptal</AlertDialogCancel>
            <AlertDialogAction
              className="bg-destructive hover:bg-destructive/90"
              onClick={handleDelete}
              data-testid="confirm-delete"
            >
              Sil
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
};

export default Inventory;
