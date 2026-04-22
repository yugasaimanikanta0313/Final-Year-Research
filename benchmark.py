import pandas as pd
# from your_model_module import predict_spike  # Replace with your actual import

df = pd.read_csv('dataset/kubernetes_resource_allocation_dataset.csv')

results = []
for idx, row in df.iterrows():
    # model_decision = predict_spike(row)  # Replace with your actual model call
    threshold_decision = row['cpu_usage'] > 0.8  # Example threshold
    results.append({
        'timestamp': row.get('timestamp', idx),
        # 'model': model_decision,
        'threshold': threshold_decision
    })

results_df = pd.DataFrame(results)
results_df.to_csv('benchmark_results.csv', index=False)