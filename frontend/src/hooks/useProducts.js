import { useCallback, useEffect, useState } from 'react';
import { apiRequest } from '../api/client';

export function useProducts() {
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const reload = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiRequest('/products');
      setProducts(data?.products || []);
    } catch (err) {
      setError(err.message || 'Could not load products.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  const addProduct = useCallback(async ({ name, price }) => {
    const data = await apiRequest('/products', {
      method: 'POST',
      body: { name, price },
    });
    await reload();
    return data.product;
  }, [reload]);

  const deleteProduct = useCallback(async (id) => {
    await apiRequest(`/products/${id}`, {
      method: 'DELETE',
      body: {},
    });
    await reload();
  }, [reload]);

  return {
    products,
    loading,
    error,
    reload,
    addProduct,
    deleteProduct,
  };
}
