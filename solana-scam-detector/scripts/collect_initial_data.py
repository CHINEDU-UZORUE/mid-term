{
 "cells": [
  {
   "cell_type": "code",
   "execution_count": null,
   "id": "f97302ec",
   "metadata": {},
   "outputs": [],
   "source": [
    "from data_collection import SimplifiedDataCollector\n",
    "\n",
    "collector = SimplifiedDataCollector()\n",
    "\n",
    "# Get NEW tokens from last 48 hours\n",
    "print(\"Getting new tokens from DexScreener...\")\n",
    "new_tokens = collector.get_new_tokens_dexscreener(\n",
    "    hours_ago=48,\n",
    "    min_liquidity=5000  # Only tokens with $5k+ liquidity\n",
    ")\n",
    "\n",
    "print(f\"Found {len(new_tokens)} tokens\")\n",
    "\n",
    "\n",
    "# Collect data\n",
    "if new_tokens:\n",
    "    df = collector.collect_dataset(\n",
    "        token_addresses=new_tokens[:100],  # Limit to 100 for testing\n",
    "        output_file=\"data/raw/initial_dataset.csv\",\n",
    "       batch_size=10  # Save every 10 tokens\n",
    "    )\n",
    "    \n",
    "    print(\"\\nDataset preview:\")\n",
    "    print(df.head())\n",
    "    print(f\"\\nShape: {df.shape}\")\n",
    "    print(f\"\\nColumns: {list(df.columns)}\")"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": null,
   "id": "81c8ea0d",
   "metadata": {},
   "outputs": [],
   "source": []
  }
 ],
 "metadata": {
  "kernelspec": {
   "display_name": "base",
   "language": "python",
   "name": "python3"
  },
  "language_info": {
   "codemirror_mode": {
    "name": "ipython",
    "version": 3
   },
   "file_extension": ".py",
   "mimetype": "text/x-python",
   "name": "python",
   "nbconvert_exporter": "python",
   "pygments_lexer": "ipython3",
   "version": "3.11.7"
  }
 },
 "nbformat": 4,
 "nbformat_minor": 5
}
