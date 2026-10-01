function PurchaseForm() {
    return (
      <div>
        <h1>Should I Buy This?</h1>
  
        <form>
          <div>
            <label>What are you buying?</label>
            <input type="text" placeholder="MacBook Pro" />
          </div>
  
          <div>
            <label>Price</label>
            <input type="number" placeholder="1299" />
          </div>
  
          <div>
            <label>Category</label>
            <select>
              <option>Technology</option>
              <option>Clothing</option>
              <option>Food</option>
              <option>Entertainment</option>
            </select>
          </div>
  
          <button type="submit">Analyze Purchase</button>
        </form>
      </div>
    );
  }
  
  export default PurchaseForm;