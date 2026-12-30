# Testing the app on a QA site

For a person with administrator access to a **test site** (never production) with ERPNext and the app installed.

## 1. Markup

1. Open the default selling price list (Selling Settings): "Prices are stored" is empty. Set "Markup, %" of an Item Group to 56.
2. Submit a Purchase Receipt with an item of this group at 100: the receipt is submitted, a message says to choose how prices are
   stored, no price changed.
3. Choose "With VAT" and submit another receipt at 100: the selling price is 156. Receive a box of 12 at 1200: still 156 a piece.
4. Receive it at 50: the price goes **down** to 78. Cancel that receipt: the price **stays** 78.
5. Set the markup to 0: a receipt changes nothing.

## 2. Tags and labels

1. On the receipt press "Print Labels", save, press Print: "Price Tag 65x37" shows one tag per received piece.
2. Item list, select several items, Actions > "Print Labels"; "Set Quantity" 5; print "Label 58x40".
3. Change the Item Price and open the saved document again: it prints the new price.
4. An item without a price: the price tag page names it and prints no tags; the label comes without a price.

## 3. Prices without VAT

1. Choose "Without VAT" in the price list while the company has no default Sales Taxes and Charges Template: nothing is printed, the
   message names the items.
2. Make a sales template with 20% on the net total the default one: a price of 100 is printed as 120. Give the item (or its group) an
   Item Tax Template with 7% on the same tax account: 107.
3. Compare with a new Sales Invoice for one piece of the same item: its total is the price on the tag.
4. Give the item an Item Tax Template on another tax account: nothing is printed (with "Automatically add Taxes and Charges from Item
   Tax Template" on in Accounts Settings). The same for a POS Profile of this price list without the sales template.

## 4. The printer (needs a real label printer and a scanner)

1. Download the PDF of "Label 58x40" and print it on the 58 x 40 mm roll at 100% scale (no "fit to page"): one label per piece of the
   roll, nothing cut off. Print the same from the browser's Print button.
2. Scan an EAN-13 and a Code 128 label.
3. Print "Price Tag 65x37" on A4 at 100% scale: 21 tags, each 65 x 37 mm by the ruler.
