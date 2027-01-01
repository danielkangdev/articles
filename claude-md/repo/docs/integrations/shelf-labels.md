# Electronic shelf labels

The labels on the shelves show how many units are available. They listen to one event, `stock.changed`, and show the number in it. They never ask us. If the available number of a SKU in a warehouse changes and there is no event, the label is wrong until the next one.

The batteries last about two years. Spare ones are in the drawer under the label printer.
