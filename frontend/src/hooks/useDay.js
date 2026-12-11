import { useCallback, useEffect, useState } from 'react';
import { apiRequest } from '../api/client';

export function useDay() {
  const [dayData, setDayData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const reload = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiRequest('/day/current');
      setDayData(data);
    } catch (err) {
      setError(err.message || 'Could not load today’s sales.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  const addPurchase = useCallback(
    async ({ productId, quantity, paymentMethod, clientRequestId }) => {
      const data = await apiRequest('/purchases', {
        method: 'POST',
        body: {
          product_id: productId,
          quantity,
          payment_method: paymentMethod,
          client_request_id: clientRequestId,
        },
      });
      await reload();
      return data.purchase;
    },
    [reload]
  );

  const deletePurchase = useCallback(
    async (purchaseId) => {
      await apiRequest(`/purchases/${purchaseId}`, {
        method: 'DELETE',
        body: {},
      });
      await reload();
    },
    [reload]
  );

  const reconcilePreview = useCallback(
    async ({ openingCash, openingCashPaid, closingCashPaid }) => {
      return apiRequest('/day/reconcile-preview', {
        method: 'POST',
        body: {
          opening_cash: openingCash,
          opening_cash_paid: openingCashPaid,
          closing_cash_paid: closingCashPaid,
        },
      });
    },
    []
  );

  return {
    dayData,
    loading,
    error,
    reload,
    addPurchase,
    deletePurchase,
    reconcilePreview,
  };
}
